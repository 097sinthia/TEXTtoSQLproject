"""
Run comprehensive evaluation of Text2SQL system.
Executes all accuracy tests and generates evaluation report.
"""

import sys
from pathlib import Path
import json
from datetime import datetime
from typing import List, Dict, Any

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import config
from src.database import DatabaseManager
from src.text2sql_engine import Text2SQLEngine
from src.utils import setup_logging, print_success, print_error, print_info, Timer

logger = setup_logging(log_level="INFO")


class EvaluationRunner:
    """Runs evaluation tests and generates reports."""
    
    def __init__(self):
        """Initialize evaluation runner."""
        self.db_manager = DatabaseManager(readonly=True)
        self.engine = Text2SQLEngine(self.db_manager)
        self.results: List[Dict[str, Any]] = []
    
    def evaluate_questions(self, questions: List[Dict[str, str]]):
        """
        Evaluate a list of questions.
        
        Args:
            questions: List of dicts with 'category', 'question', 'description'
        """
        print_info(f"\nEvaluating {len(questions)} questions...")
        
        for i, q_data in enumerate(questions):
            print_info(f"\n[{i+1}/{len(questions)}] {q_data['description']}")
            
            with Timer() as timer:
                result = self.engine.execute_question(q_data['question'])
            
            evaluation = {
                'category': q_data['category'],
                'description': q_data['description'],
                'question': q_data['question'],
                'sql_query': result.get('sql_query'),
                'success': result.get('success'),
                'error': result.get('error'),
                'row_count': result.get('metadata', {}).get('row_count', 0),
                'execution_time': result.get('metadata', {}).get('execution_time', 0),
                'total_time': timer.get_elapsed(),
                'quality_metrics': result.get('metadata', {}).get('quality_metrics', {})
            }
            
            self.results.append(evaluation)
            
            if result['success']:
                print_success(f"  ✓ Success ({evaluation['row_count']} rows, {evaluation['execution_time']:.2f}s)")
            else:
                print_error(f"  ✗ Failed: {result.get('error')}")
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate evaluation report."""
        total = len(self.results)
        successful = sum(1 for r in self.results if r['success'])
        failed = total - successful
        
        success_rate = (successful / total * 100) if total > 0 else 0
        
        # Breakdown by category
        categories = {}
        for result in self.results:
            cat = result['category']
            if cat not in categories:
                categories[cat] = {'total': 0, 'successful': 0}
            categories[cat]['total'] += 1
            if result['success']:
                categories[cat]['successful'] += 1
        
        # Calculate category success rates
        for cat in categories:
            total = categories[cat]['total']
            successful = categories[cat]['successful']
            categories[cat]['success_rate'] = (successful / total * 100) if total > 0 else 0
        
        # Execution time statistics
        exec_times = [r['execution_time'] for r in self.results if r['success']]
        avg_exec_time = sum(exec_times) / len(exec_times) if exec_times else 0
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_questions': total,
                'successful': successful,
                'failed': failed,
                'success_rate': success_rate,
                'average_execution_time': avg_exec_time
            },
            'by_category': categories,
            'detailed_results': self.results
        }
        
        return report
    
    def save_report(self, report: Dict[str, Any], output_file: Path):
        """Save report to JSON file."""
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print_success(f"\nReport saved to {output_file}")
    
    def print_summary(self, report: Dict[str, Any]):
        """Print report summary."""
        print_info("\n" + "=" * 60)
        print_info("EVALUATION SUMMARY")
        print_info("=" * 60)
        
        summary = report['summary']
        print(f"\nTotal Questions: {summary['total_questions']}")
        print(f"Successful: {summary['successful']} ({summary['success_rate']:.1f}%)")
        print(f"Failed: {summary['failed']}")
        print(f"Average Execution Time: {summary['average_execution_time']:.3f}s")
        
        print_info("\nBreakdown by Category:")
        for cat, stats in report['by_category'].items():
            print(f"  {cat}:")
            print(f"    Success: {stats['successful']}/{stats['total']} ({stats['success_rate']:.1f}%)")


def get_test_questions() -> List[Dict[str, str]]:
    """Get list of test questions."""
    return [
        # Simple queries
        {
            'category': 'Simple',
            'description': 'Count non-discontinued products',
            'question': 'How many products are currently not discontinued?'
        },
        {
            'category': 'Simple',
            'description': 'List German customers',
            'question': 'List all customers from Germany'
        },
        {
            'category': 'Simple',
            'description': 'Most expensive product price',
            'question': 'What is the unit price of the most expensive product?'
        },
        {
            'category': 'Simple',
            'description': 'Orders in 1997',
            'question': 'Show all orders shipped in 1997'
        },
        {
            'category': 'Simple',
            'description': 'Sales representatives',
            'question': 'Which employees have the job title Sales Representative?'
        },
        
        # Intermediate queries
        {
            'category': 'Intermediate',
            'description': 'Revenue per category',
            'question': 'What is the total revenue per product category?'
        },
        {
            'category': 'Intermediate',
            'description': 'Employee with most orders',
            'question': 'Which employee has processed the most orders?'
        },
        {
            'category': 'Intermediate',
            'description': 'Top 5 customers',
            'question': 'List the top 5 customers by total order value'
        },
        {
            'category': 'Intermediate',
            'description': 'Average order by country',
            'question': 'What is the average order value by country?'
        },
        {
            'category': 'Intermediate',
            'description': 'Out of stock products',
            'question': 'Which products are out of stock but not discontinued?'
        },
        
        # Complex queries
        {
            'category': 'Complex',
            'description': 'Customer lifetime value',
            'question': 'What is the average order value by customer, sorted by total lifetime value?'
        },
        {
            'category': 'Complex',
            'description': 'Yearly sales per category',
            'question': 'Show the yearly sales for each product category'
        },
    ]


def main():
    """Main evaluation function."""
    print_info("=" * 60)
    print_info("Text2SQL System Evaluation")
    print_info("=" * 60)
    
    try:
        # Initialize evaluator
        evaluator = EvaluationRunner()
        
        # Get test questions
        questions = get_test_questions()
        
        # Run evaluation
        evaluator.evaluate_questions(questions)
        
        # Generate report
        report = evaluator.generate_report()
        
        # Save report
        output_file = Path(__file__).parent.parent / "evaluation_results.json"
        evaluator.save_report(report, output_file)
        
        # Print summary
        evaluator.print_summary(report)
        
        print_success("\nEvaluation completed successfully!")
        
        return 0
    
    except Exception as e:
        print_error(f"Evaluation failed: {e}")
        logger.exception("Evaluation error")
        return 1


if __name__ == "__main__":
    sys.exit(main())

