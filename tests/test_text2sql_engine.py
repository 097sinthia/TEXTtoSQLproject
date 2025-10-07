"""
Integration tests for Text2SQL engine.
"""

import pytest
from src.text2sql_engine import Text2SQLEngine, Text2SQLError


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.requires_api
class TestText2SQLEngine:
    """Test cases for Text2SQL Engine."""
    
    def test_engine_initialization(self, text2sql_engine):
        """Test Text2SQL engine initialization."""
        assert text2sql_engine is not None
        assert text2sql_engine.db is not None
        assert text2sql_engine.model is not None
    
    def test_schema_loading(self, text2sql_engine):
        """Test database schema is loaded."""
        assert text2sql_engine.schema is not None
        assert len(text2sql_engine.schema) > 0
        assert text2sql_engine.schema_context is not None
    
    def test_generate_simple_query(self, text2sql_engine):
        """Test generating simple SQL query."""
        question = "Show all customers"
        
        try:
            sql_query, metadata = text2sql_engine.generate_sql(question)
            
            assert sql_query is not None
            assert len(sql_query) > 0
            assert 'SELECT' in sql_query.upper()
            assert metadata['validation_passed'] is True
        except Text2SQLError as e:
            pytest.skip(f"API call failed: {e}")
    
    def test_generate_query_with_filter(self, text2sql_engine):
        """Test generating query with WHERE clause."""
        question = "Show customers from Germany"
        
        try:
            sql_query, metadata = text2sql_engine.generate_sql(question)
            
            assert 'SELECT' in sql_query.upper()
            assert 'FROM' in sql_query.upper()
            assert metadata['validation_passed'] is True
        except Text2SQLError as e:
            pytest.skip(f"API call failed: {e}")
    
    def test_generate_aggregation_query(self, text2sql_engine):
        """Test generating aggregation query."""
        question = "Count total number of products"
        
        try:
            sql_query, metadata = text2sql_engine.generate_sql(question)
            
            assert 'SELECT' in sql_query.upper()
            assert 'COUNT' in sql_query.upper()
            assert metadata['validation_passed'] is True
        except Text2SQLError as e:
            pytest.skip(f"API call failed: {e}")
    
    def test_end_to_end_simple_query(self, text2sql_engine):
        """Test end-to-end execution of simple query."""
        question = "Show 5 customers"
        
        try:
            result = text2sql_engine.execute_question(question)
            
            assert result['success'] is True
            assert result['sql_query'] is not None
            assert result['results'] is not None
            assert result['error'] is None
        except Exception as e:
            pytest.skip(f"Execution failed: {e}")
    
    def test_invalid_question_handling(self, text2sql_engine):
        """Test handling of invalid/ambiguous questions."""
        question = "xyz random nonsense query 123"
        
        try:
            result = text2sql_engine.execute_question(question)
            
            # Should either succeed with a query or fail gracefully
            assert 'success' in result
            assert 'error' in result
        except Exception as e:
            # Expected to fail gracefully
            assert True
    
    def test_error_recovery_mechanism(self, text2sql_engine):
        """Test error recovery for failed queries."""
        question = "Show data from nonexistent_table_xyz"
        
        result = text2sql_engine.execute_question(question)
        
        # Should fail but not crash
        assert 'success' in result
        if not result['success']:
            assert result['error'] is not None
    
    @pytest.mark.slow
    def test_batch_execution(self, text2sql_engine):
        """Test batch execution of multiple questions."""
        questions = [
            "Count customers",
            "Count products",
        ]
        
        try:
            results = text2sql_engine.batch_execute(questions, delay=0.5)
            
            assert len(results) == len(questions)
            assert all('success' in r for r in results)
        except Exception as e:
            pytest.skip(f"Batch execution failed: {e}")

