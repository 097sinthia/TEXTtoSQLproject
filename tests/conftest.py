"""
Pytest configuration and fixtures for Text2SQL Analytics System tests.
"""

import pytest
import pandas as pd
from pathlib import Path
import sys
import os

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import config
from src.database import DatabaseManager, SchemaManager
from src.data_loader import DataLoader, DataNormalizer
from src.text2sql_engine import Text2SQLEngine
from src.query_validator import QueryValidator


@pytest.fixture(scope="session")
def test_data_dir():
    """Fixture for test data directory."""
    return Path(__file__).parent / "test_data"


@pytest.fixture(scope="session")
def sample_dataframe():
    """Fixture for sample DataFrame."""
    return pd.DataFrame({
        'id': [1, 2, 3, 4, 5],
        'name': ['Alice', 'Bob', 'Charlie', 'David', 'Eve'],
        'age': [25, 30, 35, 40, 45],
        'department': ['Sales', 'Engineering', 'Sales', 'HR', 'Engineering']
    })


@pytest.fixture(scope="session")
def db_manager():
    """
    Fixture for database manager with readonly access.
    Uses actual database connection if available.
    """
    try:
        manager = DatabaseManager(readonly=True)
        yield manager
        manager.close()
    except Exception as e:
        pytest.skip(f"Database not available: {e}")


@pytest.fixture(scope="session")
def db_manager_write():
    """
    Fixture for database manager with write access.
    Uses actual database connection if available.
    """
    try:
        manager = DatabaseManager(readonly=False)
        yield manager
        manager.close()
    except Exception as e:
        pytest.skip(f"Database not available: {e}")


@pytest.fixture
def query_validator():
    """Fixture for query validator."""
    return QueryValidator()


@pytest.fixture
def text2sql_engine(db_manager):
    """
    Fixture for Text2SQL engine.
    Requires database and Gemini API key.
    """
    try:
        engine = Text2SQLEngine(db_manager)
        return engine
    except Exception as e:
        pytest.skip(f"Text2SQL engine not available: {e}")


@pytest.fixture
def sample_queries():
    """Fixture for sample SQL queries."""
    return {
        'valid_select': "SELECT * FROM customers WHERE country = 'USA'",
        'valid_join': """
            SELECT c.customer_id, c.company_name, COUNT(o.order_id) as order_count
            FROM customers c
            LEFT JOIN orders o ON c.customer_id = o.customer_id
            GROUP BY c.customer_id, c.company_name
        """,
        'invalid_insert': "INSERT INTO customers (name) VALUES ('Test')",
        'invalid_drop': "DROP TABLE customers",
        'sql_injection': "SELECT * FROM users WHERE id = 1; DROP TABLE users--",
        'invalid_update': "UPDATE customers SET name = 'Test' WHERE id = 1",
    }


@pytest.fixture
def expected_results():
    """Fixture for expected query results for accuracy testing."""
    return {
        'total_products': 77,
        'total_customers': 91,
        'total_orders': 830,
        'discontinued_products': 8,
        'german_customers': 11,
    }


def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers",
        "unit: Unit tests for individual components"
    )
    config.addinivalue_line(
        "markers",
        "integration: Integration tests for component interactions"
    )
    config.addinivalue_line(
        "markers",
        "accuracy: Accuracy tests for Text2SQL generation"
    )
    config.addinivalue_line(
        "markers",
        "slow: Tests that take longer to run"
    )
    config.addinivalue_line(
        "markers",
        "requires_db: Tests that require database connection"
    )
    config.addinivalue_line(
        "markers",
        "requires_api: Tests that require API access"
    )

