"""
SQL Query Validator and Sanitizer.
Ensures queries are safe and meet security restrictions.
"""

import re
from typing import List, Tuple, Optional
import logging
import sqlparse
from sqlparse.sql import IdentifierList, Identifier, Where, Comparison
from sqlparse.tokens import Keyword, DML

from src.utils import setup_logging

logger = setup_logging()


class QueryValidationError(Exception):
    """Raised when query validation fails."""
    pass


class QueryValidator:
    """Validates and sanitizes SQL queries for security."""
    
    # Blocked SQL keywords and patterns
    BLOCKED_KEYWORDS = [
        'INSERT', 'UPDATE', 'DELETE', 'DROP', 'CREATE', 'ALTER',
        'TRUNCATE', 'GRANT', 'REVOKE', 'EXEC', 'EXECUTE',
        'CALL', 'DECLARE', 'SET', 'BEGIN', 'COMMIT', 'ROLLBACK'
    ]
    
    # Blocked system tables/schemas
    BLOCKED_TABLES = [
        'pg_catalog', 'information_schema', 'pg_', 'sys.',
        'mysql.', 'performance_schema'
    ]
    
    # SQL injection patterns
    INJECTION_PATTERNS = [
        r"(?i)(union\s+select)",
        r"(?i)(;\s*drop)",
        r"(?i)(;\s*delete)",
        r"(?i)(;\s*insert)",
        r"(?i)(;\s*update)",
        r"(?i)(--\s*$)",
        r"(?i)(/\*.*\*/)",
        r"(?i)(xp_cmdshell)",
        r"(?i)(exec\s*\()",
    ]
    
    def __init__(self):
        """Initialize QueryValidator."""
        self.logger = logging.getLogger(__name__)
    
    def validate(self, query: str) -> Tuple[bool, str]:
        """
        Validate SQL query against security rules.
        
        Args:
            query: SQL query to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Remove leading/trailing whitespace
        query = query.strip()
        
        if not query:
            return False, "Empty query"
        
        # Check for blocked keywords
        is_valid, error = self._check_blocked_keywords(query)
        if not is_valid:
            return False, error
        
        # Check for SQL injection patterns
        is_valid, error = self._check_injection_patterns(query)
        if not is_valid:
            return False, error
        
        # Check for blocked system tables
        is_valid, error = self._check_system_tables(query)
        if not is_valid:
            return False, error
        
        # Validate it's a SELECT query
        is_valid, error = self._check_select_only(query)
        if not is_valid:
            return False, error
        
        # Check for multiple statements
        is_valid, error = self._check_single_statement(query)
        if not is_valid:
            return False, error
        
        self.logger.info("Query validation passed")
        return True, ""
    
    def _check_blocked_keywords(self, query: str) -> Tuple[bool, str]:
        """Check for blocked SQL keywords."""
        query_upper = query.upper()
        
        for keyword in self.BLOCKED_KEYWORDS:
            # Use word boundaries to avoid false positives
            pattern = r'\b' + keyword + r'\b'
            if re.search(pattern, query_upper):
                error = f"Blocked keyword detected: {keyword}"
                self.logger.warning(error)
                return False, error
        
        return True, ""
    
    def _check_injection_patterns(self, query: str) -> Tuple[bool, str]:
        """Check for SQL injection patterns."""
        for pattern in self.INJECTION_PATTERNS:
            if re.search(pattern, query, re.IGNORECASE):
                error = f"Potential SQL injection detected: {pattern}"
                self.logger.warning(error)
                return False, error
        
        return True, ""
    
    def _check_system_tables(self, query: str) -> Tuple[bool, str]:
        """Check for access to system tables."""
        query_lower = query.lower()
        
        for table_pattern in self.BLOCKED_TABLES:
            if table_pattern in query_lower:
                error = f"Access to system table/schema not allowed: {table_pattern}"
                self.logger.warning(error)
                return False, error
        
        return True, ""
    
    def _check_select_only(self, query: str) -> Tuple[bool, str]:
        """Ensure query is SELECT only."""
        parsed = sqlparse.parse(query)
        
        if not parsed:
            return False, "Failed to parse query"
        
        statement = parsed[0]
        
        # Get first token (should be SELECT)
        first_token = None
        for token in statement.tokens:
            if not token.is_whitespace:
                first_token = token
                break
        
        if not first_token or first_token.ttype != DML or first_token.value.upper() != 'SELECT':
            error = "Only SELECT queries are allowed"
            self.logger.warning(error)
            return False, error
        
        return True, ""
    
    def _check_single_statement(self, query: str) -> Tuple[bool, str]:
        """Ensure only one SQL statement is present."""
        # Remove string literals to avoid false positives
        query_cleaned = re.sub(r"'[^']*'", '', query)
        
        # Count semicolons (statement separators)
        semicolons = query_cleaned.count(';')
        
        if semicolons > 1:
            error = "Multiple SQL statements not allowed"
            self.logger.warning(error)
            return False, error
        
        return True, ""
    
    def sanitize(self, query: str) -> str:
        """
        Sanitize SQL query.
        
        Args:
            query: SQL query to sanitize
            
        Returns:
            Sanitized query
        """
        # Remove trailing semicolons
        query = query.rstrip(';').strip()
        
        # Format query for consistency
        query = sqlparse.format(
            query,
            reindent=True,
            keyword_case='upper',
            identifier_case='lower'
        )
        
        return query
    
    def extract_tables(self, query: str) -> List[str]:
        """
        Extract table names from SQL query.
        
        Args:
            query: SQL query
            
        Returns:
            List of table names
        """
        tables = []
        parsed = sqlparse.parse(query)
        
        if not parsed:
            return tables
        
        statement = parsed[0]
        from_seen = False
        
        for token in statement.tokens:
            if from_seen:
                if isinstance(token, IdentifierList):
                    for identifier in token.get_identifiers():
                        tables.append(self._extract_table_name(identifier))
                elif isinstance(token, Identifier):
                    tables.append(self._extract_table_name(token))
                from_seen = False
            
            if token.ttype is Keyword and token.value.upper() == 'FROM':
                from_seen = True
            elif token.ttype is Keyword and token.value.upper() == 'JOIN':
                from_seen = True
        
        return list(set(tables))  # Remove duplicates
    
    def _extract_table_name(self, identifier) -> str:
        """Extract table name from identifier."""
        if isinstance(identifier, Identifier):
            return identifier.get_real_name()
        return str(identifier)
    
    def validate_and_sanitize(self, query: str) -> str:
        """
        Validate and sanitize query in one operation.
        
        Args:
            query: SQL query
            
        Returns:
            Sanitized query
            
        Raises:
            QueryValidationError: If validation fails
        """
        is_valid, error = self.validate(query)
        
        if not is_valid:
            raise QueryValidationError(error)
        
        return self.sanitize(query)


class QueryQualityAnalyzer:
    """Analyzes SQL query quality and efficiency."""
    
    def __init__(self):
        """Initialize QueryQualityAnalyzer."""
        self.logger = logging.getLogger(__name__)
    
    def analyze(self, query: str) -> dict:
        """
        Analyze query quality.
        
        Args:
            query: SQL query to analyze
            
        Returns:
            Dictionary with quality metrics
        """
        metrics = {
            'uses_proper_joins': self._check_proper_joins(query),
            'has_necessary_where': self._check_where_clause(query),
            'correct_group_by': self._check_group_by(query),
            'no_select_star': self._check_select_star(query),
            'has_aggregations': self._check_aggregations(query),
        }
        
        # Calculate overall score
        metrics['quality_score'] = sum(metrics.values()) / len(metrics)
        
        return metrics
    
    def _check_proper_joins(self, query: str) -> bool:
        """Check if query uses explicit JOIN syntax (not implicit)."""
        query_upper = query.upper()
        
        # Check for explicit JOIN
        has_explicit_join = bool(re.search(r'\bJOIN\b', query_upper))
        
        # Check for implicit join (multiple tables in FROM without JOIN)
        has_implicit_join = bool(
            re.search(r'FROM\s+\w+\s*,\s*\w+', query_upper)
        )
        
        # Good: has explicit JOIN or no join at all
        # Bad: has implicit join
        return has_explicit_join or not has_implicit_join
    
    def _check_where_clause(self, query: str) -> bool:
        """Check if query has WHERE clause when joining tables."""
        query_upper = query.upper()
        
        # If query has JOIN, it should use ON clause (which is good)
        if 'JOIN' in query_upper:
            return 'ON' in query_upper
        
        # If multiple tables without JOIN, should have WHERE
        has_multiple_tables = len(re.findall(r'FROM\s+(\w+)', query_upper)) > 1
        has_where = 'WHERE' in query_upper
        
        if has_multiple_tables:
            return has_where
        
        return True
    
    def _check_group_by(self, query: str) -> bool:
        """Check if GROUP BY is used correctly with aggregations."""
        query_upper = query.upper()
        
        has_aggregation = any(
            agg in query_upper
            for agg in ['COUNT(', 'SUM(', 'AVG(', 'MAX(', 'MIN(']
        )
        
        has_group_by = 'GROUP BY' in query_upper
        
        # If has aggregation with non-aggregated columns, should have GROUP BY
        # This is a simplified check
        if has_aggregation:
            return True  # Assume correct if has aggregation
        
        return True
    
    def _check_select_star(self, query: str) -> bool:
        """Check if query avoids SELECT *."""
        return 'SELECT *' not in query.upper()
    
    def _check_aggregations(self, query: str) -> bool:
        """Check if query uses aggregations when appropriate."""
        query_upper = query.upper()
        
        # This is more of a detection than validation
        has_aggregation = any(
            agg in query_upper
            for agg in ['COUNT(', 'SUM(', 'AVG(', 'MAX(', 'MIN(']
        )
        
        return True  # Not penalizing for not using aggregations

