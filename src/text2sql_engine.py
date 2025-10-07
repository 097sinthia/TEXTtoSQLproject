"""
Text2SQL Engine using Google Gemini API.
Converts natural language questions to SQL queries.
"""

import google.generativeai as genai
from typing import Dict, List, Optional, Tuple, Any
import logging
import json
import time

from src.config import config
from src.database import DatabaseManager
from src.query_validator import QueryValidator, QueryValidationError, QueryQualityAnalyzer
from src.utils import setup_logging, Timer

logger = setup_logging()


class Text2SQLError(Exception):
    """Raised when Text2SQL conversion fails."""
    pass


class Text2SQLEngine:
    """Converts natural language to SQL using Gemini API."""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize Text2SQL Engine.
        
        Args:
            db_manager: DatabaseManager instance for readonly queries
        """
        self.db = db_manager
        self.validator = QueryValidator()
        self.quality_analyzer = QueryQualityAnalyzer()
        self.logger = logging.getLogger(__name__)
        
        # Initialize Gemini API
        if not config.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")
        
        genai.configure(api_key=config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel('gemini-pro')
        
        # Load database schema
        self.schema = self._load_schema()
        self.schema_context = self._build_schema_context()
    
    def _load_schema(self) -> Dict[str, Any]:
        """Load database schema for context."""
        try:
            schema = self.db.get_database_schema()
            self.logger.info(f"Loaded schema with {len(schema)} tables")
            return schema
        except Exception as e:
            self.logger.error(f"Failed to load schema: {e}")
            return {}
    
    def _build_schema_context(self) -> str:
        """
        Build schema context string for LLM.
        
        Returns:
            Formatted schema description
        """
        if not self.schema:
            return "No schema available"
        
        context_parts = ["# Database Schema\n"]
        
        for table_name, table_info in self.schema.items():
            context_parts.append(f"\n## Table: {table_name}")
            
            # Add columns
            if table_info.get('columns'):
                context_parts.append("\n### Columns:")
                for col in table_info['columns']:
                    col_name = col['name']
                    col_type = col['type']
                    nullable = "NULL" if col.get('nullable', True) else "NOT NULL"
                    context_parts.append(f"  - {col_name}: {col_type} {nullable}")
            
            # Add primary key
            if table_info.get('primary_key'):
                pk = table_info['primary_key']
                if pk.get('constrained_columns'):
                    context_parts.append(f"\n  Primary Key: {', '.join(pk['constrained_columns'])}")
            
            # Add foreign keys
            if table_info.get('foreign_keys'):
                context_parts.append("\n### Foreign Keys:")
                for fk in table_info['foreign_keys']:
                    fk_cols = ', '.join(fk.get('constrained_columns', []))
                    ref_table = fk.get('referred_table', '')
                    ref_cols = ', '.join(fk.get('referred_columns', []))
                    context_parts.append(f"  - {fk_cols} -> {ref_table}({ref_cols})")
        
        return '\n'.join(context_parts)
    
    def _build_prompt(self, question: str) -> str:
        """
        Build prompt for Gemini API.
        
        Args:
            question: Natural language question
            
        Returns:
            Formatted prompt
        """
        prompt = f"""You are an expert SQL query generator for PostgreSQL databases.

{self.schema_context}

## Task
Convert the following natural language question into a valid PostgreSQL SELECT query.

## Requirements
1. Generate ONLY a SELECT query (no INSERT, UPDATE, DELETE, etc.)
2. Use proper JOIN syntax (not implicit joins with commas)
3. Include appropriate WHERE clauses for filtering
4. Use column aliases for better readability
5. Follow PostgreSQL syntax standards
6. Return ONLY the SQL query, no explanations or markdown formatting
7. Do not include semicolons at the end
8. Use lowercase for table and column names

## Question
{question}

## SQL Query
"""
        return prompt
    
    def generate_sql(
        self,
        question: str,
        validate: bool = True
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Generate SQL query from natural language question.
        
        Args:
            question: Natural language question
            validate: Whether to validate generated SQL
            
        Returns:
            Tuple of (sql_query, metadata)
            
        Raises:
            Text2SQLError: If generation fails
        """
        metadata = {
            'question': question,
            'generation_time': 0.0,
            'validation_passed': False,
            'quality_metrics': {}
        }
        
        try:
            # Generate SQL using Gemini
            with Timer() as timer:
                prompt = self._build_prompt(question)
                response = self.model.generate_content(prompt)
                sql_query = response.text.strip()
            
            metadata['generation_time'] = timer.get_elapsed()
            
            # Clean up the response
            sql_query = self._clean_generated_sql(sql_query)
            
            self.logger.info(f"Generated SQL in {timer.get_elapsed():.3f}s")
            self.logger.debug(f"Generated SQL: {sql_query}")
            
            # Validate if requested
            if validate:
                try:
                    sql_query = self.validator.validate_and_sanitize(sql_query)
                    metadata['validation_passed'] = True
                    
                    # Analyze quality
                    metadata['quality_metrics'] = self.quality_analyzer.analyze(sql_query)
                    
                except QueryValidationError as e:
                    metadata['validation_error'] = str(e)
                    raise Text2SQLError(f"Generated query failed validation: {e}")
            
            return sql_query, metadata
        
        except Exception as e:
            self.logger.error(f"Failed to generate SQL: {e}")
            raise Text2SQLError(f"SQL generation failed: {e}")
    
    def _clean_generated_sql(self, sql: str) -> str:
        """
        Clean up generated SQL query.
        
        Args:
            sql: Raw SQL from LLM
            
        Returns:
            Cleaned SQL query
        """
        # Remove markdown code blocks
        sql = sql.replace('```sql', '').replace('```', '').strip()
        
        # Remove trailing semicolons
        sql = sql.rstrip(';').strip()
        
        # Remove leading/trailing whitespace
        sql = sql.strip()
        
        return sql
    
    def execute_question(
        self,
        question: str,
        return_df: bool = False
    ) -> Dict[str, Any]:
        """
        Execute natural language question end-to-end.
        
        Args:
            question: Natural language question
            return_df: Whether to return results as DataFrame
            
        Returns:
            Dictionary with query, results, and metadata
        """
        result = {
            'question': question,
            'sql_query': None,
            'results': None,
            'success': False,
            'error': None,
            'metadata': {}
        }
        
        try:
            # Generate SQL
            sql_query, gen_metadata = self.generate_sql(question)
            result['sql_query'] = sql_query
            result['metadata'].update(gen_metadata)
            
            # Execute query
            if return_df:
                data, exec_time = self.db.execute_query_df(sql_query)
            else:
                data, exec_time = self.db.execute_query(sql_query)
            
            result['results'] = data
            result['metadata']['execution_time'] = exec_time
            result['metadata']['row_count'] = len(data)
            result['success'] = True
            
            self.logger.info(
                f"Successfully executed question, returned {len(data)} rows "
                f"in {exec_time:.3f}s"
            )
        
        except Exception as e:
            result['error'] = str(e)
            result['success'] = False
            self.logger.error(f"Failed to execute question: {e}")
        
        return result
    
    def batch_execute(
        self,
        questions: List[str],
        delay: float = 1.0
    ) -> List[Dict[str, Any]]:
        """
        Execute multiple questions in batch.
        
        Args:
            questions: List of natural language questions
            delay: Delay between requests (for rate limiting)
            
        Returns:
            List of result dictionaries
        """
        results = []
        
        for i, question in enumerate(questions):
            self.logger.info(f"Processing question {i+1}/{len(questions)}")
            
            result = self.execute_question(question)
            results.append(result)
            
            # Rate limiting
            if i < len(questions) - 1:
                time.sleep(delay)
        
        return results
    
    def explain_query(self, sql_query: str) -> str:
        """
        Get natural language explanation of SQL query.
        
        Args:
            sql_query: SQL query to explain
            
        Returns:
            Natural language explanation
        """
        prompt = f"""Explain the following SQL query in simple, natural language:

{sql_query}

Provide a clear, concise explanation of what this query does."""
        
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            self.logger.error(f"Failed to explain query: {e}")
            return "Could not generate explanation"
    
    def suggest_improvements(self, sql_query: str) -> str:
        """
        Suggest improvements for SQL query.
        
        Args:
            sql_query: SQL query to improve
            
        Returns:
            Suggestions for improvement
        """
        prompt = f"""Analyze the following SQL query and suggest performance improvements:

{sql_query}

{self.schema_context}

Provide specific, actionable suggestions for:
1. Index usage
2. Query optimization
3. Better practices"""
        
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            self.logger.error(f"Failed to generate suggestions: {e}")
            return "Could not generate suggestions"


class QueryCache:
    """Simple in-memory cache for query results."""
    
    def __init__(self, max_size: int = 100):
        """
        Initialize QueryCache.
        
        Args:
            max_size: Maximum number of cached queries
        """
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.max_size = max_size
        self.access_count: Dict[str, int] = {}
    
    def get(self, question: str) -> Optional[Dict[str, Any]]:
        """
        Get cached result for question.
        
        Args:
            question: Natural language question
            
        Returns:
            Cached result or None
        """
        key = self._hash_question(question)
        if key in self.cache:
            self.access_count[key] = self.access_count.get(key, 0) + 1
            return self.cache[key]
        return None
    
    def set(self, question: str, result: Dict[str, Any]):
        """
        Cache result for question.
        
        Args:
            question: Natural language question
            result: Query result to cache
        """
        key = self._hash_question(question)
        
        # Evict least accessed if cache is full
        if len(self.cache) >= self.max_size:
            least_accessed = min(self.access_count.items(), key=lambda x: x[1])
            del self.cache[least_accessed[0]]
            del self.access_count[least_accessed[0]]
        
        self.cache[key] = result
        self.access_count[key] = 0
    
    def _hash_question(self, question: str) -> str:
        """Generate hash key for question."""
        return question.lower().strip()
    
    def clear(self):
        """Clear cache."""
        self.cache.clear()
        self.access_count.clear()

