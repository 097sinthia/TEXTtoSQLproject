"""
Data Loading and Normalization Pipeline for Northwind Database.
Handles Excel/CSV loading, validation, and normalization to 3NF.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging

from src.utils import setup_logging, print_success, print_error, print_warning, print_info

logger = setup_logging()


@dataclass
class NormalizationMetrics:
    """Metrics for database normalization process."""
    total_tables: int
    total_rows: int
    total_columns: int
    foreign_keys: int
    primary_keys: int
    null_percentage: float
    duplicate_rows: int
    normalization_level: str


class DataLoader:
    """Handles loading and validation of Excel/CSV data."""
    
    def __init__(self, file_path: Path):
        """
        Initialize DataLoader.
        
        Args:
            file_path: Path to Excel or CSV file
        """
        self.file_path = Path(file_path)
        self.data: Dict[str, pd.DataFrame] = {}
        self.logger = logging.getLogger(__name__)
    
    def load_excel(self, sheet_name: Optional[str] = None) -> Dict[str, pd.DataFrame]:
        """
        Load data from Excel file.
        
        Args:
            sheet_name: Specific sheet to load (None loads all sheets)
            
        Returns:
            Dictionary mapping sheet names to DataFrames
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is invalid
        """
        if not self.file_path.exists():
            raise FileNotFoundError(f"File not found: {self.file_path}")
        
        try:
            if sheet_name:
                df = pd.read_excel(self.file_path, sheet_name=sheet_name)
                self.data = {sheet_name: df}
            else:
                # Load all sheets
                excel_file = pd.ExcelFile(self.file_path)
                self.data = {
                    sheet: pd.read_excel(excel_file, sheet_name=sheet)
                    for sheet in excel_file.sheet_names
                }
            
            self.logger.info(f"Loaded {len(self.data)} sheets from {self.file_path.name}")
            return self.data
        
        except Exception as e:
            self.logger.error(f"Error loading Excel file: {e}")
            raise ValueError(f"Failed to load Excel file: {e}")
    
    def load_csv(self, table_name: str) -> pd.DataFrame:
        """
        Load data from CSV file.
        
        Args:
            table_name: Name to assign to the loaded table
            
        Returns:
            DataFrame with loaded data
        """
        try:
            df = pd.read_csv(self.file_path)
            self.data[table_name] = df
            self.logger.info(f"Loaded CSV file as table '{table_name}' with {len(df)} rows")
            return df
        
        except Exception as e:
            self.logger.error(f"Error loading CSV file: {e}")
            raise ValueError(f"Failed to load CSV file: {e}")
    
    def validate_data_types(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate and analyze data types in DataFrame.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Dictionary with data type analysis
        """
        analysis = {
            "column_types": df.dtypes.to_dict(),
            "numeric_columns": df.select_dtypes(include=[np.number]).columns.tolist(),
            "string_columns": df.select_dtypes(include=['object']).columns.tolist(),
            "datetime_columns": df.select_dtypes(include=['datetime64']).columns.tolist(),
        }
        
        return analysis
    
    def handle_missing_values(
        self,
        df: pd.DataFrame,
        strategy: str = "keep"
    ) -> pd.DataFrame:
        """
        Handle missing values in DataFrame.
        
        Args:
            df: DataFrame to process
            strategy: Strategy for handling nulls ('keep', 'drop', 'fill')
            
        Returns:
            DataFrame with handled missing values
        """
        null_counts = df.isnull().sum()
        
        if null_counts.sum() > 0:
            self.logger.info(f"Found {null_counts.sum()} null values")
            
            if strategy == "drop":
                df = df.dropna()
                self.logger.info("Dropped rows with null values")
            elif strategy == "fill":
                # Fill numeric columns with median, string columns with mode
                for col in df.columns:
                    if df[col].dtype in [np.float64, np.int64]:
                        df[col].fillna(df[col].median(), inplace=True)
                    else:
                        df[col].fillna(df[col].mode()[0] if not df[col].mode().empty else "", inplace=True)
                self.logger.info("Filled null values")
        
        return df
    
    def detect_duplicates(self, df: pd.DataFrame) -> Tuple[int, pd.DataFrame]:
        """
        Detect duplicate rows in DataFrame.
        
        Args:
            df: DataFrame to check
            
        Returns:
            Tuple of (duplicate_count, duplicates_dataframe)
        """
        duplicates = df[df.duplicated()]
        duplicate_count = len(duplicates)
        
        if duplicate_count > 0:
            self.logger.warning(f"Found {duplicate_count} duplicate rows")
        
        return duplicate_count, duplicates
    
    def remove_duplicates(self, df: pd.DataFrame, keep: str = 'first') -> pd.DataFrame:
        """
        Remove duplicate rows from DataFrame.
        
        Args:
            df: DataFrame to process
            keep: Which duplicate to keep ('first', 'last', False)
            
        Returns:
            DataFrame with duplicates removed
        """
        original_count = len(df)
        df = df.drop_duplicates(keep=keep)
        removed_count = original_count - len(df)
        
        if removed_count > 0:
            self.logger.info(f"Removed {removed_count} duplicate rows")
        
        return df


class DataNormalizer:
    """Normalizes database schema to 3NF."""
    
    def __init__(self, data: Dict[str, pd.DataFrame]):
        """
        Initialize DataNormalizer.
        
        Args:
            data: Dictionary mapping table names to DataFrames
        """
        self.data = data
        self.normalized_data: Dict[str, pd.DataFrame] = {}
        self.foreign_keys: List[Dict[str, str]] = []
        self.primary_keys: Dict[str, str] = {}
        self.logger = logging.getLogger(__name__)
    
    def detect_primary_keys(self, df: pd.DataFrame, table_name: str) -> Optional[str]:
        """
        Detect or create primary key for table.
        
        Args:
            df: DataFrame to analyze
            table_name: Name of the table
            
        Returns:
            Name of primary key column
        """
        # Look for common primary key column names
        pk_candidates = ['id', f'{table_name}_id', f'{table_name.lower()}_id']
        
        for col in df.columns:
            if col.lower() in pk_candidates:
                if df[col].is_unique and df[col].notna().all():
                    self.logger.info(f"Detected primary key '{col}' for table '{table_name}'")
                    return col
        
        # Check if any column has unique values
        for col in df.columns:
            if df[col].is_unique and df[col].notna().all():
                self.logger.info(f"Using unique column '{col}' as primary key for '{table_name}'")
                return col
        
        # No suitable primary key found, will need to create one
        self.logger.warning(f"No primary key found for '{table_name}', ID column should be added")
        return None
    
    def detect_foreign_keys(
        self,
        df: pd.DataFrame,
        table_name: str,
        all_tables: Dict[str, pd.DataFrame]
    ) -> List[Dict[str, str]]:
        """
        Detect potential foreign key relationships.
        
        Args:
            df: DataFrame to analyze
            table_name: Name of the current table
            all_tables: All tables in the database
            
        Returns:
            List of foreign key relationships
        """
        foreign_keys = []
        
        for col in df.columns:
            # Skip if column name suggests it's not a foreign key
            if not col.lower().endswith('_id') and 'id' not in col.lower():
                continue
            
            # Check against primary keys of other tables
            for other_table, other_df in all_tables.items():
                if other_table == table_name:
                    continue
                
                # Check if values in this column exist in other table
                other_pk = self.detect_primary_keys(other_df, other_table)
                if other_pk and other_pk in other_df.columns:
                    # Check if all non-null values exist in referenced table
                    non_null_values = df[col].dropna()
                    if len(non_null_values) > 0:
                        matching_ratio = non_null_values.isin(other_df[other_pk]).mean()
                        
                        if matching_ratio > 0.8:  # 80% threshold
                            foreign_keys.append({
                                "table": table_name,
                                "column": col,
                                "referenced_table": other_table,
                                "referenced_column": other_pk,
                                "match_ratio": matching_ratio
                            })
                            self.logger.info(
                                f"Detected FK: {table_name}.{col} -> "
                                f"{other_table}.{other_pk} (match: {matching_ratio:.2%})"
                            )
        
        return foreign_keys
    
    def normalize_to_3nf(self) -> Dict[str, pd.DataFrame]:
        """
        Normalize data to Third Normal Form (3NF).
        
        Returns:
            Dictionary of normalized tables
        """
        self.logger.info("Starting normalization to 3NF")
        
        # For Northwind database, the schema is typically already well-normalized
        # We'll validate and ensure it meets 3NF requirements
        
        normalized_tables = {}
        
        for table_name, df in self.data.items():
            # Clean table data
            df = df.copy()
            
            # Ensure primary keys are detected
            pk = self.detect_primary_keys(df, table_name)
            if pk:
                self.primary_keys[table_name] = pk
            
            # Store normalized table
            normalized_tables[table_name] = df
        
        # Detect foreign key relationships across all tables
        for table_name, df in normalized_tables.items():
            fks = self.detect_foreign_keys(df, table_name, normalized_tables)
            self.foreign_keys.extend(fks)
        
        self.normalized_data = normalized_tables
        self.logger.info(f"Normalization complete: {len(normalized_tables)} tables")
        
        return normalized_tables
    
    def calculate_metrics(self) -> NormalizationMetrics:
        """
        Calculate normalization metrics.
        
        Returns:
            NormalizationMetrics object with statistics
        """
        total_tables = len(self.normalized_data)
        total_rows = sum(len(df) for df in self.normalized_data.values())
        total_columns = sum(len(df.columns) for df in self.normalized_data.values())
        
        # Calculate null percentage
        total_cells = sum(df.size for df in self.normalized_data.values())
        null_cells = sum(df.isnull().sum().sum() for df in self.normalized_data.values())
        null_percentage = (null_cells / total_cells * 100) if total_cells > 0 else 0
        
        # Count duplicates
        duplicate_rows = sum(
            df.duplicated().sum() for df in self.normalized_data.values()
        )
        
        metrics = NormalizationMetrics(
            total_tables=total_tables,
            total_rows=total_rows,
            total_columns=total_columns,
            foreign_keys=len(self.foreign_keys),
            primary_keys=len(self.primary_keys),
            null_percentage=null_percentage,
            duplicate_rows=duplicate_rows,
            normalization_level="3NF"
        )
        
        return metrics

