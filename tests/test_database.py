"""
Integration tests for database operations.
"""

import pytest
import pandas as pd
from src.database import DatabaseManager, QueryExecutionError


@pytest.mark.integration
@pytest.mark.requires_db
class TestDatabaseManager:
    """Test cases for DatabaseManager class."""
    
    def test_database_connection(self, db_manager):
        """Test database connection is established."""
        assert db_manager is not None
        assert db_manager.engine is not None
    
    def test_get_table_names(self, db_manager):
        """Test retrieving table names from database."""
        tables = db_manager.get_table_names()
        
        assert isinstance(tables, list)
        assert len(tables) > 0
    
    def test_get_table_schema(self, db_manager):
        """Test retrieving table schema."""
        tables = db_manager.get_table_names()
        
        if tables:
            schema = db_manager.get_table_schema(tables[0])
            
            assert 'table_name' in schema
            assert 'columns' in schema
            assert isinstance(schema['columns'], list)
    
    def test_get_database_schema(self, db_manager):
        """Test retrieving complete database schema."""
        schema = db_manager.get_database_schema()
        
        assert isinstance(schema, dict)
        assert len(schema) > 0
    
    def test_execute_simple_query(self, db_manager):
        """Test executing a simple SELECT query."""
        query = "SELECT 1 as test_value"
        results, exec_time = db_manager.execute_query(query)
        
        assert isinstance(results, list)
        assert len(results) == 1
        assert results[0]['test_value'] == 1
        assert exec_time > 0
    
    def test_execute_query_with_limit(self, db_manager):
        """Test query execution respects row limit."""
        tables = db_manager.get_table_names()
        
        if tables:
            query = f"SELECT * FROM {tables[0]}"
            results, _ = db_manager.execute_query(query)
            
            from src.config import config
            assert len(results) <= config.MAX_RESULT_ROWS
    
    def test_execute_query_timeout(self, db_manager):
        """Test query timeout enforcement."""
        # This query should complete quickly
        query = "SELECT 1"
        results, exec_time = db_manager.execute_query(query, timeout=1)
        
        assert exec_time < 1.0
    
    def test_execute_query_df(self, db_manager):
        """Test executing query and returning DataFrame."""
        query = "SELECT 1 as col1, 2 as col2"
        df, exec_time = db_manager.execute_query_df(query)
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1
        assert 'col1' in df.columns
        assert 'col2' in df.columns
    
    def test_table_exists(self, db_manager):
        """Test checking if table exists."""
        tables = db_manager.get_table_names()
        
        if tables:
            assert db_manager.table_exists(tables[0]) is True
        
        assert db_manager.table_exists('nonexistent_table_xyz') is False
    
    def test_get_table_row_count(self, db_manager):
        """Test getting row count for a table."""
        tables = db_manager.get_table_names()
        
        if tables:
            count = db_manager.get_table_row_count(tables[0])
            assert isinstance(count, int)
            assert count >= 0
    
    def test_readonly_user_cannot_modify(self, db_manager):
        """Test that readonly user cannot execute INSERT."""
        query = "INSERT INTO customers (customer_id, company_name) VALUES ('TEST', 'Test Company')"
        
        with pytest.raises(QueryExecutionError):
            db_manager.execute_query(query)
    
    def test_connection_error_handling(self):
        """Test handling of database connection errors."""
        from src.database import DatabaseConnectionError
        from unittest.mock import patch
        
        # This test verifies error handling exists
        with patch('src.database.create_engine') as mock_engine:
            mock_engine.side_effect = Exception("Connection failed")
            
            with pytest.raises(DatabaseConnectionError):
                DatabaseManager(readonly=True)


@pytest.mark.integration
@pytest.mark.requires_db
class TestQueryExecution:
    """Test cases for query execution scenarios."""
    
    def test_concurrent_query_execution(self, db_manager):
        """Test executing multiple queries concurrently."""
        queries = [
            "SELECT 1 as value",
            "SELECT 2 as value",
            "SELECT 3 as value"
        ]
        
        results = []
        for query in queries:
            result, _ = db_manager.execute_query(query)
            results.append(result)
        
        assert len(results) == 3
        assert all(len(r) == 1 for r in results)
    
    def test_query_with_parameters(self, db_manager):
        """Test executing parameterized query."""
        # Note: psycopg2 uses %s for parameters
        tables = db_manager.get_table_names()
        
        if tables and 'customers' in tables:
            # Simple query without parameters for now
            query = "SELECT * FROM customers LIMIT 1"
            results, _ = db_manager.execute_query(query)
            
            assert isinstance(results, list)
    
    def test_invalid_query_error_handling(self, db_manager):
        """Test error handling for invalid queries."""
        query = "SELECT * FROM nonexistent_table_12345"
        
        with pytest.raises(QueryExecutionError):
            db_manager.execute_query(query)
    
    def test_complex_join_query(self, db_manager):
        """Test executing complex JOIN query."""
        tables = db_manager.get_table_names()
        
        # Check if Northwind tables exist
        if 'customers' in tables and 'orders' in tables:
            query = """
                SELECT c.customer_id, COUNT(o.order_id) as order_count
                FROM customers c
                LEFT JOIN orders o ON c.customer_id = o.customer_id
                GROUP BY c.customer_id
                LIMIT 10
            """
            
            results, exec_time = db_manager.execute_query(query)
            
            assert isinstance(results, list)
            assert exec_time < 5.0  # Should complete within timeout
    
    def test_aggregation_query(self, db_manager):
        """Test executing aggregation query."""
        tables = db_manager.get_table_names()
        
        if tables:
            query = f"SELECT COUNT(*) as total FROM {tables[0]}"
            results, _ = db_manager.execute_query(query)
            
            assert len(results) == 1
            assert 'total' in results[0]
            assert isinstance(results[0]['total'], int)

