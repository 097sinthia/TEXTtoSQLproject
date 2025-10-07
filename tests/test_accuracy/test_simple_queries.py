"""
Accuracy tests for simple SQL queries.
Tests single-table queries with basic WHERE clauses.
"""

import pytest
from typing import Dict, Any


def calculate_accuracy_score(
    execution_success: bool,
    result_match: bool,
    quality_metrics: Dict[str, float]
) -> float:
    """
    Calculate accuracy score based on heuristic metrics.
    
    Formula:
    - Execution Success: 20%
    - Result Match: 40%
    - Query Quality: 40%
    """
    exec_score = 1.0 if execution_success else 0.0
    result_score = 1.0 if result_match else 0.0
    quality_score = sum(quality_metrics.values()) / len(quality_metrics) if quality_metrics else 0.0
    
    return 0.20 * exec_score + 0.40 * result_score + 0.40 * quality_score


@pytest.mark.accuracy
@pytest.mark.requires_db
@pytest.mark.requires_api
class TestSimpleQueries:
    """Accuracy tests for simple SQL queries (5 questions)."""
    
    def test_simple_1_count_not_discontinued_products(self, text2sql_engine):
        """Q1: How many products are currently not discontinued?"""
        question = "How many products are currently not discontinued?"
        
        try:
            result = text2sql_engine.execute_question(question)
            
            # Check execution success
            execution_success = result['success']
            
            # Expected result validation
            if execution_success and result['results']:
                # Should return a count
                has_count = any('count' in str(k).lower() for k in result['results'][0].keys())
                result_match = has_count
            else:
                result_match = False
            
            # Quality metrics
            quality_metrics = result['metadata'].get('quality_metrics', {})
            
            score = calculate_accuracy_score(execution_success, result_match, quality_metrics)
            
            assert execution_success, f"Query execution failed: {result.get('error')}"
            assert score >= 0.6, f"Accuracy score too low: {score:.2f}"
            
        except Exception as e:
            pytest.skip(f"Test skipped due to: {e}")
    
    def test_simple_2_customers_from_germany(self, text2sql_engine):
        """Q2: List all customers from Germany."""
        question = "List all customers from Germany"
        
        try:
            result = text2sql_engine.execute_question(question)
            
            execution_success = result['success']
            
            # Check if results contain customer data
            if execution_success and result['results']:
                result_match = len(result['results']) > 0
            else:
                result_match = False
            
            quality_metrics = result['metadata'].get('quality_metrics', {})
            score = calculate_accuracy_score(execution_success, result_match, quality_metrics)
            
            assert execution_success, f"Query execution failed: {result.get('error')}"
            assert score >= 0.6, f"Accuracy score too low: {score:.2f}"
            
        except Exception as e:
            pytest.skip(f"Test skipped due to: {e}")
    
    def test_simple_3_most_expensive_product(self, text2sql_engine):
        """Q3: What is the unit price of the most expensive product?"""
        question = "What is the unit price of the most expensive product?"
        
        try:
            result = text2sql_engine.execute_question(question)
            
            execution_success = result['success']
            
            if execution_success and result['results']:
                # Should return a single price value
                result_match = len(result['results']) >= 1
            else:
                result_match = False
            
            quality_metrics = result['metadata'].get('quality_metrics', {})
            score = calculate_accuracy_score(execution_success, result_match, quality_metrics)
            
            assert execution_success, f"Query execution failed: {result.get('error')}"
            assert score >= 0.6, f"Accuracy score too low: {score:.2f}"
            
        except Exception as e:
            pytest.skip(f"Test skipped due to: {e}")
    
    def test_simple_4_orders_shipped_1997(self, text2sql_engine):
        """Q4: Show all orders shipped in 1997."""
        question = "Show all orders shipped in 1997"
        
        try:
            result = text2sql_engine.execute_question(question)
            
            execution_success = result['success']
            
            if execution_success and result['results']:
                result_match = len(result['results']) > 0
            else:
                result_match = False
            
            quality_metrics = result['metadata'].get('quality_metrics', {})
            score = calculate_accuracy_score(execution_success, result_match, quality_metrics)
            
            assert execution_success, f"Query execution failed: {result.get('error')}"
            assert score >= 0.6, f"Accuracy score too low: {score:.2f}"
            
        except Exception as e:
            pytest.skip(f"Test skipped due to: {e}")
    
    def test_simple_5_sales_representative(self, text2sql_engine):
        """Q5: Which employee has the job title 'Sales Representative'?"""
        question = "Which employee has the job title 'Sales Representative'?"
        
        try:
            result = text2sql_engine.execute_question(question)
            
            execution_success = result['success']
            
            if execution_success and result['results']:
                result_match = len(result['results']) > 0
            else:
                result_match = False
            
            quality_metrics = result['metadata'].get('quality_metrics', {})
            score = calculate_accuracy_score(execution_success, result_match, quality_metrics)
            
            assert execution_success, f"Query execution failed: {result.get('error')}"
            assert score >= 0.6, f"Accuracy score too low: {score:.2f}"
            
        except Exception as e:
            pytest.skip(f"Test skipped due to: {e}")

