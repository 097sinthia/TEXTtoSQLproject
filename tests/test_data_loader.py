"""
Unit tests for data loading and normalization.
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path

from src.data_loader import DataLoader, DataNormalizer


@pytest.mark.unit
class TestDataLoader:
    """Test cases for DataLoader class."""
    
    def test_load_valid_dataframe(self, sample_dataframe):
        """Test loading valid DataFrame."""
        assert len(sample_dataframe) == 5
        assert list(sample_dataframe.columns) == ['id', 'name', 'age', 'department']
    
    def test_validate_data_types(self, sample_dataframe):
        """Test data type validation."""
        loader = DataLoader(Path("dummy.csv"))
        loader.data = {'test': sample_dataframe}
        
        analysis = loader.validate_data_types(sample_dataframe)
        
        assert 'column_types' in analysis
        assert 'numeric_columns' in analysis
        assert 'age' in analysis['numeric_columns']
        assert 'name' in analysis['string_columns']
    
    def test_handle_missing_values_keep(self):
        """Test handling missing values with keep strategy."""
        df = pd.DataFrame({
            'id': [1, 2, 3, None, 5],
            'name': ['A', 'B', None, 'D', 'E']
        })
        
        loader = DataLoader(Path("dummy.csv"))
        result = loader.handle_missing_values(df, strategy='keep')
        
        assert result.isnull().sum().sum() == 2
    
    def test_handle_missing_values_drop(self):
        """Test handling missing values with drop strategy."""
        df = pd.DataFrame({
            'id': [1, 2, 3, None, 5],
            'name': ['A', 'B', 'C', 'D', 'E']
        })
        
        loader = DataLoader(Path("dummy.csv"))
        result = loader.handle_missing_values(df, strategy='drop')
        
        assert len(result) == 4
        assert result.isnull().sum().sum() == 0
    
    def test_detect_duplicates(self):
        """Test duplicate detection."""
        df = pd.DataFrame({
            'id': [1, 2, 2, 3, 3],
            'name': ['A', 'B', 'B', 'C', 'C']
        })
        
        loader = DataLoader(Path("dummy.csv"))
        dup_count, duplicates = loader.detect_duplicates(df)
        
        assert dup_count == 2
        assert len(duplicates) == 2
    
    def test_remove_duplicates(self):
        """Test duplicate removal."""
        df = pd.DataFrame({
            'id': [1, 2, 2, 3, 3],
            'name': ['A', 'B', 'B', 'C', 'C']
        })
        
        loader = DataLoader(Path("dummy.csv"))
        result = loader.remove_duplicates(df)
        
        assert len(result) == 3
        assert list(result['id']) == [1, 2, 3]
    
    def test_load_nonexistent_file(self):
        """Test loading nonexistent file raises error."""
        loader = DataLoader(Path("nonexistent.xlsx"))
        
        with pytest.raises(FileNotFoundError):
            loader.load_excel()


@pytest.mark.unit
class TestDataNormalizer:
    """Test cases for DataNormalizer class."""
    
    def test_detect_primary_keys(self):
        """Test primary key detection."""
        df = pd.DataFrame({
            'id': [1, 2, 3, 4, 5],
            'name': ['A', 'B', 'C', 'D', 'E']
        })
        
        normalizer = DataNormalizer({'test': df})
        pk = normalizer.detect_primary_keys(df, 'test')
        
        assert pk == 'id'
    
    def test_detect_primary_keys_no_unique_column(self):
        """Test primary key detection with no unique column."""
        df = pd.DataFrame({
            'name': ['A', 'B', 'A', 'B'],
            'value': [1, 2, 1, 2]
        })
        
        normalizer = DataNormalizer({'test': df})
        pk = normalizer.detect_primary_keys(df, 'test')
        
        assert pk is None
    
    def test_detect_foreign_keys(self):
        """Test foreign key detection."""
        customers = pd.DataFrame({
            'customer_id': [1, 2, 3],
            'name': ['Alice', 'Bob', 'Charlie']
        })
        
        orders = pd.DataFrame({
            'order_id': [101, 102, 103],
            'customer_id': [1, 2, 1],
            'amount': [100, 200, 150]
        })
        
        tables = {'customers': customers, 'orders': orders}
        normalizer = DataNormalizer(tables)
        
        fks = normalizer.detect_foreign_keys(orders, 'orders', tables)
        
        assert len(fks) >= 1
        assert any(fk['column'] == 'customer_id' for fk in fks)
    
    def test_normalize_to_3nf(self):
        """Test normalization to 3NF."""
        customers = pd.DataFrame({
            'customer_id': [1, 2, 3],
            'name': ['Alice', 'Bob', 'Charlie']
        })
        
        orders = pd.DataFrame({
            'order_id': [101, 102, 103],
            'customer_id': [1, 2, 1],
            'amount': [100, 200, 150]
        })
        
        data = {'customers': customers, 'orders': orders}
        normalizer = DataNormalizer(data)
        
        normalized = normalizer.normalize_to_3nf()
        
        assert len(normalized) == 2
        assert 'customers' in normalized
        assert 'orders' in normalized
    
    def test_calculate_metrics(self):
        """Test metrics calculation."""
        df1 = pd.DataFrame({
            'id': [1, 2, 3],
            'name': ['A', 'B', 'C']
        })
        
        df2 = pd.DataFrame({
            'id': [1, 2],
            'value': [10, 20]
        })
        
        data = {'table1': df1, 'table2': df2}
        normalizer = DataNormalizer(data)
        normalizer.normalize_to_3nf()
        
        metrics = normalizer.calculate_metrics()
        
        assert metrics.total_tables == 2
        assert metrics.total_rows == 5
        assert metrics.normalization_level == '3NF'

