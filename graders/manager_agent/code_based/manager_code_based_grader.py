"""
Manager Agent - Code-Based Grader
==================================
Evaluates Manager Agent routing accuracy using deterministic checks.

Primary Check: agent_used == expected_agent

Usage:
    python manager_code_based_grader.py

Output:
    - JSON results file with pass/fail per query
    - Summary statistics (accuracy, pass rate)
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any


class ManagerCodeBasedGrader:
    """Code-based grader for Manager Agent routing evaluation."""
    
    def __init__(self, queries_file: str):
        """
        Initialize grader.
        
        Args:
        queries_file: Path to JSON file with test queries
        """
        # Simple path resolution - just check if file exists
        queries_path = Path(queries_file)
        if not queries_path.is_absolute():
            # If relative, resolve relative to grader file location
            queries_path = Path(__file__).parent / queries_file
        
        self.queries_file = queries_path
        self.queries = self._load_queries()
        self.results = []

        
    def _load_queries(self) -> List[Dict[str, Any]]:
        """Load test queries from JSON file."""
        with open(self.queries_file, 'r') as f:
            data = json.load(f)
        return data['queries']
    
    def check_routing(self, response: Dict[str, Any], expected_agent: str) -> Dict[str, Any]:
        """
        Check if Manager routed to correct agent.
        
        Args:
            response: Manager agent response dictionary
            expected_agent: Expected agent name
            
        Returns:
            Dictionary with check results
        """
        actual_agent = response.get('agent_used', None)
        
        # Primary check: Exact match
        routing_correct = (actual_agent == expected_agent)
        
        check_result = {
            'check_name': 'routing_accuracy',
            'expected_agent': expected_agent,
            'actual_agent': actual_agent,
            'passed': routing_correct,
            'error': None
        }
        
        # Additional validation: Check response structure
        required_fields = ['query', 'query_type', 'agent_used', 'answer', 'reasoning']
        missing_fields = [field for field in required_fields if field not in response]
        
        if missing_fields:
            check_result['error'] = f"Missing required fields: {missing_fields}"
            check_result['passed'] = False
        
        return check_result
    
    def evaluate_query(self, query_data: Dict[str, Any], manager_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate a single query.
        
        Args:
            query_data: Query metadata from test suite
            manager_response: Response from Manager Agent
            
        Returns:
            Evaluation result dictionary
        """
        check_result = self.check_routing(manager_response, query_data['expected_agent'])
        
        result = {
            'query_id': query_data['id'],
            'query': query_data['query'],
            'expected_agent': query_data['expected_agent'],
            'actual_agent': check_result['actual_agent'],
            'category': query_data['category'],
            'difficulty': query_data['difficulty'],
            'passed': check_result['passed'],
            'error': check_result['error'],
            'reasoning': manager_response.get('reasoning', 'No reasoning provided'),
            'timestamp': datetime.now().isoformat()
        }
        
        return result
    
    def run_evaluation(self, get_manager_response_func) -> Dict[str, Any]:
        """
        Run evaluation on all queries.
        
        Args:
            get_manager_response_func: Function that takes a query string and returns Manager response
            
        Returns:
            Complete evaluation results
        """
        print("="*70)
        print("MANAGER AGENT - CODE-BASED EVALUATION")
        print("="*70)
        print(f"Total queries: {len(self.queries)}")
        print()
        
        passed_count = 0
        failed_count = 0
        
        for i, query_data in enumerate(self.queries, 1):
            print(f"[{i}/{len(self.queries)}] Testing: {query_data['id']}")
            print(f"  Query: {query_data['query']}")
            print(f"  Expected: {query_data['expected_agent']}")
            
            try:
                # Get Manager response
                manager_response = get_manager_response_func(query_data['query'])
                
                # Evaluate
                result = self.evaluate_query(query_data, manager_response)
                self.results.append(result)
                
                # Print result
                if result['passed']:
                    print(f"  ✓ PASS - Routed to: {result['actual_agent']}")
                    passed_count += 1
                else:
                    print(f"  ✗ FAIL - Routed to: {result['actual_agent']}")
                    if result['error']:
                        print(f"    Error: {result['error']}")
                    failed_count += 1
                    
            except Exception as e:
                print(f"  ✗ ERROR: {str(e)}")
                self.results.append({
                    'query_id': query_data['id'],
                    'query': query_data['query'],
                    'expected_agent': query_data['expected_agent'],
                    'actual_agent': None,
                    'category': query_data['category'],
                    'difficulty': query_data['difficulty'],
                    'passed': False,
                    'error': str(e),
                    'reasoning': None,
                    'timestamp': datetime.now().isoformat()
                })
                failed_count += 1
            
            print()
        
        # Calculate statistics
        accuracy = passed_count / len(self.queries) if self.queries else 0
        
        # Statistics by category
        stats_by_category = self._calculate_category_stats()
        
        # Statistics by difficulty
        stats_by_difficulty = self._calculate_difficulty_stats()
        
        results_summary = {
            'evaluation_type': 'code_based',
            'agent': 'manager',
            'total_queries': len(self.queries),
            'passed': passed_count,
            'failed': failed_count,
            'accuracy': accuracy,
            'pass_rate': accuracy * 100,
            'timestamp': datetime.now().isoformat(),
            'stats_by_category': stats_by_category,
            'stats_by_difficulty': stats_by_difficulty,
            'individual_results': self.results
        }
        
        self._print_summary(results_summary)
        
        return results_summary
    
    def _calculate_category_stats(self) -> Dict[str, Any]:
        """Calculate statistics by category (needle/summary/memory)."""
        categories = {}
        
        for result in self.results:
            cat = result['category']
            if cat not in categories:
                categories[cat] = {'total': 0, 'passed': 0, 'failed': 0}
            
            categories[cat]['total'] += 1
            if result['passed']:
                categories[cat]['passed'] += 1
            else:
                categories[cat]['failed'] += 1
        
        # Add accuracy
        for cat in categories:
            total = categories[cat]['total']
            categories[cat]['accuracy'] = categories[cat]['passed'] / total if total > 0 else 0
        
        return categories
    
    def _calculate_difficulty_stats(self) -> Dict[str, Any]:
        """Calculate statistics by difficulty (easy/medium/hard)."""
        difficulties = {}
        
        for result in self.results:
            diff = result['difficulty']
            if diff not in difficulties:
                difficulties[diff] = {'total': 0, 'passed': 0, 'failed': 0}
            
            difficulties[diff]['total'] += 1
            if result['passed']:
                difficulties[diff]['passed'] += 1
            else:
                difficulties[diff]['failed'] += 1
        
        # Add accuracy
        for diff in difficulties:
            total = difficulties[diff]['total']
            difficulties[diff]['accuracy'] = difficulties[diff]['passed'] / total if total > 0 else 0
        
        return difficulties
    
    def _print_summary(self, results: Dict[str, Any]):
        """Print evaluation summary."""
        print("="*70)
        print("EVALUATION SUMMARY")
        print("="*70)
        print(f"Total Queries: {results['total_queries']}")
        print(f"Passed: {results['passed']} ({results['pass_rate']:.1f}%)")
        print(f"Failed: {results['failed']}")
        print(f"Accuracy: {results['accuracy']:.3f}")
        print()
        
        print("By Category:")
        for cat, stats in results['stats_by_category'].items():
            print(f"  {cat.upper()}: {stats['passed']}/{stats['total']} ({stats['accuracy']*100:.1f}%)")
        print()
        
        print("By Difficulty:")
        for diff, stats in results['stats_by_difficulty'].items():
            print(f"  {diff.capitalize()}: {stats['passed']}/{stats['total']} ({stats['accuracy']*100:.1f}%)")
        print()
    
    def save_results(self, output_file: str):
        """Save results to JSON file."""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        results_summary = {
            'evaluation_type': 'code_based',
            'agent': 'manager',
            'total_queries': len(self.queries),
            'passed': sum(1 for r in self.results if r['passed']),
            'failed': sum(1 for r in self.results if not r['passed']),
            'accuracy': sum(1 for r in self.results if r['passed']) / len(self.results) if self.results else 0,
            'timestamp': datetime.now().isoformat(),
            'stats_by_category': self._calculate_category_stats(),
            'stats_by_difficulty': self._calculate_difficulty_stats(),
            'individual_results': self.results
        }
        
        with open(output_path, 'w') as f:
            json.dump(results_summary, f, indent=2)
        
        print(f"Results saved to: {output_path}")


def main():
    """Main execution - requires integration with actual Manager Agent."""
    print("="*70)
    print("Manager Agent Code-Based Grader")
    print("="*70)
    print()
    print("NOTE: This is a template grader.")
    print("To use this grader, you need to:")
    print("  1. Import your Manager Agent")
    print("  2. Create a function to get Manager responses")
    print("  3. Pass that function to grader.run_evaluation()")
    print()
    print("Example integration:")
    print("  from manager_agent import ManagerAgent")
    print("  manager = ManagerAgent()")
    print("  grader = ManagerCodeBasedGrader('manager_code_based_queries.json')")
    print("  results = grader.run_evaluation(manager.route_query)")
    print("  grader.save_results('results/manager_code_based_results.json')")
    print()


if __name__ == "__main__":
    main()
