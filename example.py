"""
Example usage of Text2SQL Analytics System.
Demonstrates basic and advanced features.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.database import DatabaseManager
from src.text2sql_engine import Text2SQLEngine
from src.utils import print_success, print_error, print_info, format_query_result


def example_basic_usage():
    """Example: Basic question answering."""
    print_info("\n" + "="*60)
    print_info("Example 1: Basic Usage")
    print_info("="*60 + "\n")
    
    try:
        # Initialize
        db_manager = DatabaseManager(readonly=True)
        engine = Text2SQLEngine(db_manager)
        
        # Ask a question
        question = "How many customers are from Germany?"
        print_info(f"Question: {question}")
        
        result = engine.execute_question(question)
        
        if result['success']:
            print_success("\nQuery executed successfully!")
            print(f"\nGenerated SQL:\n{result['sql_query']}")
            print(f"\nResults:")
            for row in result['results']:
                print(f"  {row}")
            
            # Show metadata
            metadata = result['metadata']
            print(f"\nMetadata:")
            print(f"  Execution time: {metadata.get('execution_time', 0):.3f}s")
            print(f"  Row count: {metadata.get('row_count', 0)}")
            print(f"  Quality score: {metadata.get('quality_metrics', {}).get('quality_score', 0):.2f}")
        else:
            print_error(f"Query failed: {result['error']}")
        
        db_manager.close()
        
    except Exception as e:
        print_error(f"Error: {e}")


def example_batch_processing():
    """Example: Batch processing multiple questions."""
    print_info("\n" + "="*60)
    print_info("Example 2: Batch Processing")
    print_info("="*60 + "\n")
    
    try:
        db_manager = DatabaseManager(readonly=True)
        engine = Text2SQLEngine(db_manager)
        
        questions = [
            "Count all products",
            "List top 5 customers by order value",
            "Show categories with their product counts"
        ]
        
        print_info(f"Processing {len(questions)} questions...\n")
        
        results = engine.batch_execute(questions, delay=0.5)
        
        for i, result in enumerate(results, 1):
            print(f"\n--- Question {i} ---")
            print(f"Question: {questions[i-1]}")
            
            if result['success']:
                print_success("✓ Success")
                print(f"SQL: {result['sql_query']}")
                print(f"Rows returned: {len(result['results'])}")
            else:
                print_error(f"✗ Failed: {result['error']}")
        
        db_manager.close()
        
    except Exception as e:
        print_error(f"Error: {e}")


def example_query_analysis():
    """Example: Analyzing generated queries."""
    print_info("\n" + "="*60)
    print_info("Example 3: Query Analysis")
    print_info("="*60 + "\n")
    
    try:
        db_manager = DatabaseManager(readonly=True)
        engine = Text2SQLEngine(db_manager)
        
        question = "What is the total revenue per product category?"
        print_info(f"Question: {question}\n")
        
        # Generate SQL
        sql_query, metadata = engine.generate_sql(question)
        
        print_success("SQL Generated:")
        print(f"\n{sql_query}\n")
        
        # Show quality metrics
        print_info("Quality Metrics:")
        quality = metadata.get('quality_metrics', {})
        for metric, value in quality.items():
            if metric != 'quality_score':
                status = "✓" if value else "✗"
                print(f"  {status} {metric}: {value}")
        print(f"\n  Overall Quality Score: {quality.get('quality_score', 0):.2f}")
        
        # Get explanation
        print_info("\nQuery Explanation:")
        explanation = engine.explain_query(sql_query)
        print(f"{explanation}")
        
        db_manager.close()
        
    except Exception as e:
        print_error(f"Error: {e}")


def example_error_handling():
    """Example: Error handling for invalid questions."""
    print_info("\n" + "="*60)
    print_info("Example 4: Error Handling")
    print_info("="*60 + "\n")
    
    try:
        db_manager = DatabaseManager(readonly=True)
        engine = Text2SQLEngine(db_manager)
        
        # Try an ambiguous question
        question = "Show me something from the database"
        print_info(f"Question: {question}")
        
        result = engine.execute_question(question)
        
        if result['success']:
            print_success("Query succeeded (even with ambiguous input)")
            print(f"SQL: {result['sql_query']}")
        else:
            print_error(f"Query failed: {result['error']}")
            print_info("This is expected for ambiguous questions")
        
        db_manager.close()
        
    except Exception as e:
        print_error(f"Error: {e}")


def main():
    """Run all examples."""
    print_info("\n" + "="*60)
    print_info("Text2SQL Analytics System - Examples")
    print_info("="*60)
    
    try:
        # Run examples
        example_basic_usage()
        example_batch_processing()
        example_query_analysis()
        example_error_handling()
        
        print_info("\n" + "="*60)
        print_success("All examples completed!")
        print_info("="*60 + "\n")
        
    except KeyboardInterrupt:
        print_info("\n\nExamples interrupted by user")
    except Exception as e:
        print_error(f"\nExample execution failed: {e}")


if __name__ == "__main__":
    main()

