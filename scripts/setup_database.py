"""
Database setup script for Northwind database.
Downloads data, normalizes it, and loads into PostgreSQL.
"""

import sys
from pathlib import Path
import requests
import pandas as pd

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import config
from src.database import DatabaseManager, SchemaManager
from src.data_loader import DataLoader, DataNormalizer
from src.utils import setup_logging, print_success, print_error, print_info, print_warning

logger = setup_logging(log_level="INFO")


def download_northwind_data():
    """Download Northwind database data."""
    print_info("Downloading Northwind database...")
    
    # GitHub repository with Northwind PostgreSQL dump
    data_url = "https://raw.githubusercontent.com/pthom/northwind_psql/master/northwind.sql"
    
    output_file = config.SCHEMA_DIR / "northwind.sql"
    
    try:
        response = requests.get(data_url, timeout=30)
        response.raise_for_status()
        
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(response.text)
        
        print_success(f"Downloaded Northwind data to {output_file}")
        return output_file
    
    except Exception as e:
        print_error(f"Failed to download data: {e}")
        print_info("You can manually download from: https://github.com/pthom/northwind_psql")
        return None


def load_from_sql_dump(sql_file: Path, db_manager: DatabaseManager):
    """Load data from SQL dump file."""
    print_info(f"Loading data from {sql_file}")
    
    try:
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # Split into statements and execute
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            
            # Execute the entire SQL file
            try:
                cursor.execute(sql_content)
                conn.commit()
                print_success("Data loaded successfully")
            except Exception as e:
                print_warning(f"Some errors during loading (may be expected): {e}")
                conn.rollback()
            
            cursor.close()
    
    except Exception as e:
        print_error(f"Failed to load SQL dump: {e}")
        raise


def verify_database(db_manager: DatabaseManager):
    """Verify database is loaded correctly."""
    print_info("Verifying database...")
    
    try:
        tables = db_manager.get_table_names()
        
        if not tables:
            print_error("No tables found in database")
            return False
        
        print_success(f"Found {len(tables)} tables:")
        for table in sorted(tables):
            count = db_manager.get_table_row_count(table)
            print(f"  - {table}: {count} rows")
        
        return True
    
    except Exception as e:
        print_error(f"Verification failed: {e}")
        return False


def create_readonly_user(db_manager: DatabaseManager):
    """Create readonly database user."""
    print_info("Creating readonly user...")
    
    try:
        db_manager.create_readonly_user()
        print_success("Readonly user created")
    except Exception as e:
        print_warning(f"Readonly user creation: {e}")


def main():
    """Main setup function."""
    print_info("=" * 60)
    print_info("Northwind Database Setup")
    print_info("=" * 60)
    
    # Validate configuration
    try:
        config.validate()
    except ValueError as e:
        print_error(f"Configuration error: {e}")
        print_info("Please check your .env file")
        return 1
    
    # Download data
    sql_file = config.SCHEMA_DIR / "northwind.sql"
    
    if not sql_file.exists():
        sql_file = download_northwind_data()
        if not sql_file:
            return 1
    else:
        print_info(f"Using existing SQL file: {sql_file}")
    
    # Connect to database
    try:
        db_manager = DatabaseManager(readonly=False)
        print_success("Connected to database")
    except Exception as e:
        print_error(f"Failed to connect to database: {e}")
        print_info("Please ensure PostgreSQL is running and credentials are correct")
        return 1
    
    # Load data
    try:
        load_from_sql_dump(sql_file, db_manager)
    except Exception as e:
        print_error(f"Failed to load data: {e}")
        return 1
    
    # Verify
    if not verify_database(db_manager):
        return 1
    
    # Create readonly user
    create_readonly_user(db_manager)
    
    # Close connection
    db_manager.close()
    
    print_success("\n" + "=" * 60)
    print_success("Database setup completed successfully!")
    print_success("=" * 60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

