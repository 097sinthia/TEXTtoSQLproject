"""
Unit tests for SQL query validation and sanitization.
"""

import pytest
from src.query_validator import QueryValidator, QueryValidationError, QueryQualityAnalyzer


@pytest.mark.unit
class TestQueryValidator:
    """Test cases for QueryValidator class."""
    
    def test_allow_select_statements(self, query_validator):
        """Test that valid SELECT statements are allowed."""
        query = "SELECT * FROM customers WHERE country = 'USA'"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is True
        assert error == ""
    
    def test_block_insert_statements(self, query_validator):
        """Test that INSERT statements are blocked."""
        query = "INSERT INTO customers (name) VALUES ('Test')"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False
        assert "INSERT" in error
    
    def test_block_update_statements(self, query_validator):
        """Test that UPDATE statements are blocked."""
        query = "UPDATE customers SET name = 'Test' WHERE id = 1"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False
        assert "UPDATE" in error
    
    def test_block_delete_statements(self, query_validator):
        """Test that DELETE statements are blocked."""
        query = "DELETE FROM customers WHERE id = 1"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False
        assert "DELETE" in error
    
    def test_block_drop_statements(self, query_validator):
        """Test that DROP statements are blocked."""
        query = "DROP TABLE customers"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False
        assert "DROP" in error
    
    def test_block_create_statements(self, query_validator):
        """Test that CREATE statements are blocked."""
        query = "CREATE TABLE test (id INT)"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False
        assert "CREATE" in error
    
    def test_block_alter_statements(self, query_validator):
        """Test that ALTER statements are blocked."""
        query = "ALTER TABLE customers ADD COLUMN email VARCHAR(100)"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False
        assert "ALTER" in error
    
    def test_sql_injection_prevention_union(self, query_validator):
        """Test SQL injection prevention with UNION."""
        query = "SELECT * FROM users WHERE id = 1 UNION SELECT * FROM passwords"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False
        assert "injection" in error.lower()
    
    def test_sql_injection_prevention_drop(self, query_validator):
        """Test SQL injection prevention with DROP."""
        query = "SELECT * FROM users WHERE id = 1; DROP TABLE users--"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False
    
    def test_sql_injection_prevention_comment(self, query_validator):
        """Test SQL injection prevention with comments."""
        query = "SELECT * FROM users WHERE id = 1 -- AND role = 'admin'"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False or "comment" in error.lower()
    
    def test_block_system_table_access_pg_catalog(self, query_validator):
        """Test blocking access to pg_catalog."""
        query = "SELECT * FROM pg_catalog.pg_tables"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False
        assert "pg_catalog" in error.lower()
    
    def test_block_system_table_access_information_schema(self, query_validator):
        """Test blocking access to information_schema."""
        query = "SELECT * FROM information_schema.tables"
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is False
        assert "information_schema" in error.lower()
    
    def test_allow_complex_select_with_joins(self, query_validator):
        """Test that complex SELECT with JOINs is allowed."""
        query = """
            SELECT c.customer_id, c.company_name, COUNT(o.order_id) as order_count
            FROM customers c
            LEFT JOIN orders o ON c.customer_id = o.customer_id
            WHERE c.country = 'USA'
            GROUP BY c.customer_id, c.company_name
            ORDER BY order_count DESC
        """
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is True
    
    def test_allow_subqueries(self, query_validator):
        """Test that subqueries are allowed."""
        query = """
            SELECT * FROM customers
            WHERE customer_id IN (
                SELECT customer_id FROM orders WHERE order_date > '2024-01-01'
            )
        """
        is_valid, error = query_validator.validate(query)
        
        assert is_valid is True
    
    def test_query_timeout_enforcement(self, query_validator):
        """Test query timeout configuration is present."""
        # This is more of a configuration test
        from src.config import config
        assert config.QUERY_TIMEOUT > 0
    
    def test_sanitize_query(self, query_validator):
        """Test query sanitization."""
        query = "select * from customers where id = 1;"
        sanitized = query_validator.sanitize(query)
        
        assert sanitized.startswith("SELECT")
        assert not sanitized.endswith(";")
    
    def test_extract_tables(self, query_validator):
        """Test table extraction from query."""
        query = """
            SELECT c.name, o.order_id
            FROM customers c
            JOIN orders o ON c.id = o.customer_id
        """
        tables = query_validator.extract_tables(query)
        
        assert 'customers' in tables or 'c' in tables
        assert 'orders' in tables or 'o' in tables
    
    def test_validate_and_sanitize_success(self, query_validator):
        """Test combined validation and sanitization."""
        query = "select * from customers"
        sanitized = query_validator.validate_and_sanitize(query)
        
        assert sanitized.startswith("SELECT")
    
    def test_validate_and_sanitize_failure(self, query_validator):
        """Test combined validation and sanitization with invalid query."""
        query = "DROP TABLE customers"
        
        with pytest.raises(QueryValidationError):
            query_validator.validate_and_sanitize(query)
    
    def test_empty_query(self, query_validator):
        """Test empty query validation."""
        is_valid, error = query_validator.validate("")
        
        assert is_valid is False
        assert "empty" in error.lower()


@pytest.mark.unit
class TestQueryQualityAnalyzer:
    """Test cases for QueryQualityAnalyzer class."""
    
    def test_check_proper_joins(self):
        """Test proper JOIN detection."""
        analyzer = QueryQualityAnalyzer()
        
        good_query = "SELECT * FROM customers c JOIN orders o ON c.id = o.customer_id"
        bad_query = "SELECT * FROM customers c, orders o WHERE c.id = o.customer_id"
        
        assert analyzer._check_proper_joins(good_query) is True
        assert analyzer._check_proper_joins(bad_query) is False
    
    def test_analyze_quality(self):
        """Test overall quality analysis."""
        analyzer = QueryQualityAnalyzer()
        
        query = """
            SELECT c.name, COUNT(o.id) as order_count
            FROM customers c
            JOIN orders o ON c.id = o.customer_id
            GROUP BY c.name
        """
        
        metrics = analyzer.analyze(query)
        
        assert 'quality_score' in metrics
        assert 0 <= metrics['quality_score'] <= 1
        assert 'uses_proper_joins' in metrics

