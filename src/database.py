"""
Database Layer for PostgreSQL operations.
Handles connections, schema management, and secure query execution.
"""

import psycopg2
from psycopg2 import pool, sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from sqlalchemy import create_engine, MetaData, inspect
from sqlalchemy.pool import NullPool
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from contextlib import contextmanager
import logging
import time

from src.config import config
from src.utils import setup_logging, Timer

logger = setup_logging()


class DatabaseConnectionError(Exception):
    """Raised when database connection fails."""
    pass


class QueryExecutionError(Exception):
    """Raised when query execution fails."""
    pass


class DatabaseManager:
    """Manages PostgreSQL database connections and operations."""
    
    def __init__(self, readonly: bool = False):
        """
        Initialize DatabaseManager.
        
        Args:
            readonly: If True, use readonly user credentials
        """
        self.readonly = readonly
        self.connection_pool: Optional[pool.SimpleConnectionPool] = None
        self.engine = None
        self.logger = logging.getLogger(__name__)
        self._initialize_connection()
    
    def _initialize_connection(self):
        """Initialize database connection pool and SQLAlchemy engine."""
        try:
            db_url = config.get_db_url(readonly=self.readonly)
            
            # Create SQLAlchemy engine
            self.engine = create_engine(
                db_url,
                poolclass=NullPool,
                echo=False
            )
            
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(sql.text("SELECT 1"))
            
            self.logger.info(
                f"Database connection initialized "
                f"({'readonly' if self.readonly else 'read-write'})"
            )
        
        except Exception as e:
            self.logger.error(f"Failed to initialize database connection: {e}")
            raise DatabaseConnectionError(f"Database connection failed: {e}")
    
    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections.
        
        Yields:
            Database connection
        """
        conn = None
        try:
            conn = self.engine.raw_connection()
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            self.logger.error(f"Database connection error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def execute_query(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None,
        timeout: Optional[int] = None
    ) -> Tuple[List[Dict[str, Any]], float]:
        """
        Execute SQL query with timeout enforcement.
        
        Args:
            query: SQL query to execute
            params: Query parameters (for parameterized queries)
            timeout: Query timeout in seconds (uses config default if None)
            
        Returns:
            Tuple of (results as list of dicts, execution_time)
            
        Raises:
            QueryExecutionError: If query execution fails
        """
        if timeout is None:
            timeout = config.QUERY_TIMEOUT
        
        start_time = time.time()
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Set statement timeout
                cursor.execute(f"SET statement_timeout = {timeout * 1000}")  # milliseconds
                
                # Execute query
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                
                # Fetch results
                if cursor.description:
                    columns = [desc[0] for desc in cursor.description]
                    rows = cursor.fetchmany(config.MAX_RESULT_ROWS)
                    results = [dict(zip(columns, row)) for row in rows]
                else:
                    results = []
                
                cursor.close()
                
                execution_time = time.time() - start_time
                self.logger.info(
                    f"Query executed successfully in {execution_time:.3f}s, "
                    f"returned {len(results)} rows"
                )
                
                return results, execution_time
        
        except psycopg2.errors.QueryCanceled:
            raise QueryExecutionError(f"Query timeout exceeded ({timeout}s)")
        
        except Exception as e:
            self.logger.error(f"Query execution failed: {e}")
            raise QueryExecutionError(f"Query execution failed: {e}")
    
    def execute_query_df(
        self,
        query: str,
        timeout: Optional[int] = None
    ) -> Tuple[pd.DataFrame, float]:
        """
        Execute query and return results as DataFrame.
        
        Args:
            query: SQL query to execute
            timeout: Query timeout in seconds
            
        Returns:
            Tuple of (DataFrame with results, execution_time)
        """
        results, execution_time = self.execute_query(query, timeout=timeout)
        df = pd.DataFrame(results)
        return df, execution_time
    
    def get_table_names(self) -> List[str]:
        """
        Get list of all tables in the database.
        
        Returns:
            List of table names
        """
        try:
            inspector = inspect(self.engine)
            tables = inspector.get_table_names()
            self.logger.info(f"Found {len(tables)} tables in database")
            return tables
        
        except Exception as e:
            self.logger.error(f"Failed to get table names: {e}")
            return []
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Get schema information for a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            Dictionary with schema information
        """
        try:
            inspector = inspect(self.engine)
            
            columns = inspector.get_columns(table_name)
            pk = inspector.get_pk_constraint(table_name)
            fks = inspector.get_foreign_keys(table_name)
            indexes = inspector.get_indexes(table_name)
            
            schema = {
                "table_name": table_name,
                "columns": columns,
                "primary_key": pk,
                "foreign_keys": fks,
                "indexes": indexes
            }
            
            return schema
        
        except Exception as e:
            self.logger.error(f"Failed to get schema for {table_name}: {e}")
            return {}
    
    def get_database_schema(self) -> Dict[str, Dict[str, Any]]:
        """
        Get complete database schema.
        
        Returns:
            Dictionary mapping table names to schema information
        """
        tables = self.get_table_names()
        schema = {
            table: self.get_table_schema(table)
            for table in tables
        }
        return schema
    
    def create_readonly_user(self):
        """Create a readonly database user with SELECT-only privileges."""
        try:
            # Use admin connection
            admin_manager = DatabaseManager(readonly=False)
            
            with admin_manager.get_connection() as conn:
                conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
                cursor = conn.cursor()
                
                # Create user if doesn't exist
                cursor.execute(
                    sql.SQL("CREATE USER {} WITH PASSWORD %s").format(
                        sql.Identifier(config.DB_READONLY_USER)
                    ),
                    [config.DB_READONLY_PASSWORD]
                )
                
                # Grant SELECT privileges on all tables
                cursor.execute(
                    sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA public TO {}").format(
                        sql.Identifier(config.DB_READONLY_USER)
                    )
                )
                
                # Grant USAGE on schema
                cursor.execute(
                    sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(
                        sql.Identifier(config.DB_READONLY_USER)
                    )
                )
                
                cursor.close()
                
                self.logger.info(f"Created readonly user: {config.DB_READONLY_USER}")
        
        except psycopg2.errors.DuplicateObject:
            self.logger.info("Readonly user already exists")
        
        except Exception as e:
            self.logger.error(f"Failed to create readonly user: {e}")
            raise
    
    def load_dataframe_to_table(
        self,
        df: pd.DataFrame,
        table_name: str,
        if_exists: str = 'replace'
    ):
        """
        Load DataFrame to database table.
        
        Args:
            df: DataFrame to load
            table_name: Target table name
            if_exists: How to behave if table exists ('fail', 'replace', 'append')
        """
        try:
            df.to_sql(
                table_name,
                self.engine,
                if_exists=if_exists,
                index=False,
                method='multi',
                chunksize=1000
            )
            
            self.logger.info(
                f"Loaded {len(df)} rows to table '{table_name}'"
            )
        
        except Exception as e:
            self.logger.error(f"Failed to load data to {table_name}: {e}")
            raise
    
    def table_exists(self, table_name: str) -> bool:
        """
        Check if table exists in database.
        
        Args:
            table_name: Name of the table
            
        Returns:
            True if table exists
        """
        try:
            inspector = inspect(self.engine)
            return table_name in inspector.get_table_names()
        except Exception:
            return False
    
    def get_table_row_count(self, table_name: str) -> int:
        """
        Get row count for a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            Number of rows in the table
        """
        try:
            query = f"SELECT COUNT(*) as count FROM {table_name}"
            results, _ = self.execute_query(query)
            return results[0]['count'] if results else 0
        except Exception:
            return 0
    
    def close(self):
        """Close database connections."""
        if self.engine:
            self.engine.dispose()
            self.logger.info("Database connections closed")


class SchemaManager:
    """Manages database schema creation and migration."""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize SchemaManager.
        
        Args:
            db_manager: DatabaseManager instance
        """
        self.db = db_manager
        self.logger = logging.getLogger(__name__)
    
    def create_northwind_schema(self):
        """Create Northwind database schema with proper constraints."""
        
        schema_sql = """
        -- Drop existing tables if they exist
        DROP TABLE IF EXISTS order_details CASCADE;
        DROP TABLE IF EXISTS orders CASCADE;
        DROP TABLE IF EXISTS products CASCADE;
        DROP TABLE IF EXISTS categories CASCADE;
        DROP TABLE IF EXISTS suppliers CASCADE;
        DROP TABLE IF EXISTS customers CASCADE;
        DROP TABLE IF EXISTS employees CASCADE;
        DROP TABLE IF EXISTS shippers CASCADE;
        DROP TABLE IF EXISTS territories CASCADE;
        DROP TABLE IF EXISTS region CASCADE;
        DROP TABLE IF EXISTS employee_territories CASCADE;
        
        -- Create tables with proper constraints
        -- (Schema will be created during data loading)
        """
        
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(schema_sql)
                conn.commit()
                cursor.close()
            
            self.logger.info("Schema created successfully")
        
        except Exception as e:
            self.logger.error(f"Failed to create schema: {e}")
            raise

