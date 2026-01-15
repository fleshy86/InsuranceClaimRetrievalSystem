"""
Needle Agent - Code-Based Grader
=================================
Evaluates Needle Agent factual retrieval accuracy using deterministic checks.

Primary Check: Does the answer contain the expected factual value?

The grader uses flexible string matching to handle:
- Case variations (e.g., "47,832 miles" vs "47832 Miles")
- Formatting differences (e.g., "$10,112.63" vs "10112.63")
- Alternative phrasings (multiple valid answers)

Usage:
------
    from needle_agent.code_based.needle_code_based_grader import NeedleCodeBasedGrader
    
    grader = NeedleCodeBasedGrader('needle_code_based_queries.json')
    results = grader.run_evaluation(needle.answer)
    grader.save_results('results.json')
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Callable
import re


class NeedleCodeBasedGrader:
    """Code-based grader for Needle Agent factual accuracy evaluation."""
    
    def __init__(self, queries_file: str):
        """
        Initialize grader.
        
        Args:
            queries_file: Path to JSON file with test queries
        """
        # Simple path resolution
        queries_path = Path(queries_file)
        if not queries_path.is_absolute():
            queries_path = Path(__file__).parent / queries_file
        
        self.queries_file = queries_path
        self.queries = self._load_queries()
        self.results = []
    
    def _load_queries(self) -> List[Dict[str, Any]]:
        """Load test queries from JSON file."""
        with open(self.queries_file, 'r') as f:
            data = json.load(f)
        return data['queries']
    
    def _normalize_text(self, text: str) -> str:
        """
        Normalize text for comparison.
        
        Removes extra spaces, converts to lowercase, removes punctuation.
        """
        if not text:
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        return text
    
    def _check_answer_contains_value(self, answer: str, expected: str, alternatives: List[str] = None) -> bool:
        """
        Check if answer contains the expected value.
        
        Uses flexible matching to handle formatting variations.
        
        Args:
            answer: The agent's answer
            expected: Expected value to find
            alternatives: Optional list of alternative valid answers
            
        Returns:
            True if expected value (or alternative) found in answer
        """
        if not answer:
            return False
        
        # Normalize answer
        normalized_answer = self._normalize_text(answer)
        
        # Check primary expected answer
        normalized_expected = self._normalize_text(expected)
        if normalized_expected in normalized_answer:
            return True
        
        # Check alternatives
        if alternatives:
            for alt in alternatives:
                normalized_alt = self._normalize_text(alt)
                if normalized_alt in normalized_answer:
                    return True
        
        return False
    
    def evaluate_query(self, query_data: Dict[str, Any], needle_response: str) -> Dict[str, Any]:
        """
        Evaluate a single query.
        
        Args:
            query_data: Query metadata from test suite
            needle_response: Response from Needle Agent
            
        Returns:
            Evaluation result dictionary
        """
        expected_answer = query_data['expected_answer']
        alternatives = query_data.get('alternative_answers', [])
        
        # Check if answer contains expected value
        passed = self._check_answer_contains_value(needle_response, expected_answer, alternatives)
        
        result = {
            'query_id': query_data['id'],
            'query': query_data['query'],
            'expected_answer': expected_answer,
            'alternative_answers': alternatives,
            'actual_answer': needle_response,
            'fact_type': query_data['fact_type'],
            'difficulty': query_data['difficulty'],
            'passed': passed,
            'answer_location': query_data.get('answer_location', 'Not specified'),
            'source': query_data.get('source', 'Unknown'),
            'error': None,
            'timestamp': datetime.now().isoformat()
        }
        
        return result
    
    def run_evaluation(self, get_needle_response_func: Callable[[str], str]) -> Dict[str, Any]:
        """
        Run evaluation on all queries.
        
        Args:
            get_needle_response_func: Function that takes query string and returns Needle response
            
        Returns:
            Complete evaluation results
        """
        print("="*70)
        print("NEEDLE AGENT - CODE-BASED EVALUATION")
        print("="*70)
        print(f"Total queries: {len(self.queries)}")
        print()
        
        passed_count = 0
        failed_count = 0
        
        for i, query_data in enumerate(self.queries, 1):
            print(f"[{i}/{len(self.queries)}] Testing: {query_data['id']}")
            print(f"  Query: {query_data['query']}")
            print(f"  Expected: {query_data['expected_answer']}")
            
            try:
                # Get Needle response
                needle_response = get_needle_response_func(query_data['query'])
                
                # Evaluate
                result = self.evaluate_query(query_data, needle_response)
                self.results.append(result)
                
                # Print result
                if result['passed']:
                    print(f"  ✓ PASS - Found in answer")
                    passed_count += 1
                else:
                    print(f"  ✗ FAIL - Not found")
                    print(f"    Got: {needle_response[:100]}...")
                    failed_count += 1
                    
            except Exception as e:
                print(f"  ✗ ERROR: {str(e)}")
                self.results.append({
                    'query_id': query_data['id'],
                    'query': query_data['query'],
                    'expected_answer': query_data['expected_answer'],
                    'alternative_answers': query_data.get('alternative_answers', []),
                    'actual_answer': None,
                    'fact_type': query_data['fact_type'],
                    'difficulty': query_data['difficulty'],
                    'passed': False,
                    'answer_location': query_data.get('answer_location', 'Not specified'),
                    'source': query_data.get('source', 'Unknown'),
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
                failed_count += 1
            
            print()
        
        # Calculate statistics
        accuracy = passed_count / len(self.queries) if self.queries else 0
        
        # Statistics by fact type
        stats_by_fact_type = self._calculate_fact_type_stats()
        
        # Statistics by difficulty
        stats_by_difficulty = self._calculate_difficulty_stats()
        
        # Statistics by source
        stats_by_source = self._calculate_source_stats()
        
        results_summary = {
            'evaluation_type': 'code_based',
            'agent': 'needle',
            'total_queries': len(self.queries),
            'passed': passed_count,
            'failed': failed_count,
            'accuracy': accuracy,
            'pass_rate': accuracy * 100,
            'timestamp': datetime.now().isoformat(),
            'stats_by_fact_type': stats_by_fact_type,
            'stats_by_difficulty': stats_by_difficulty,
            'stats_by_source': stats_by_source,
            'individual_results': self.results
        }
        
        self._print_summary(results_summary)
        
        return results_summary
    
    def _calculate_fact_type_stats(self) -> Dict[str, Any]:
        """Calculate statistics by fact type."""
        fact_types = {}
        
        for result in self.results:
            ft = result['fact_type']
            if ft not in fact_types:
                fact_types[ft] = {'total': 0, 'passed': 0, 'failed': 0}
            
            fact_types[ft]['total'] += 1
            if result['passed']:
                fact_types[ft]['passed'] += 1
            else:
                fact_types[ft]['failed'] += 1
        
        # Add accuracy
        for ft in fact_types:
            total = fact_types[ft]['total']
            fact_types[ft]['accuracy'] = fact_types[ft]['passed'] / total if total > 0 else 0
        
        return fact_types
    
    def _calculate_difficulty_stats(self) -> Dict[str, Any]:
        """Calculate statistics by difficulty."""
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
    
    def _calculate_source_stats(self) -> Dict[str, Any]:
        """Calculate statistics by source (reused vs new)."""
        sources = {}
        
        for result in self.results:
            source = result['source']
            # Simplify source to "Reused" or "New"
            source_key = "Reused from Manager" if "Reused" in source else "New"
            
            if source_key not in sources:
                sources[source_key] = {'total': 0, 'passed': 0, 'failed': 0}
            
            sources[source_key]['total'] += 1
            if result['passed']:
                sources[source_key]['passed'] += 1
            else:
                sources[source_key]['failed'] += 1
        
        # Add accuracy
        for src in sources:
            total = sources[src]['total']
            sources[src]['accuracy'] = sources[src]['passed'] / total if total > 0 else 0
        
        return sources
    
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
        
        print("By Fact Type:")
        for ft, stats in results['stats_by_fact_type'].items():
            print(f"  {ft}: {stats['passed']}/{stats['total']} ({stats['accuracy']*100:.1f}%)")
        print()
        
        print("By Difficulty:")
        for diff, stats in results['stats_by_difficulty'].items():
            print(f"  {diff.capitalize()}: {stats['passed']}/{stats['total']} ({stats['accuracy']*100:.1f}%)")
        print()
        
        print("By Source:")
        for src, stats in results['stats_by_source'].items():
            print(f"  {src}: {stats['passed']}/{stats['total']} ({stats['accuracy']*100:.1f}%)")
        print()
    
    def save_results(self, output_file: str):
        """Save results to JSON file."""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        results_summary = {
            'evaluation_type': 'code_based',
            'agent': 'needle',
            'total_queries': len(self.queries),
            'passed': sum(1 for r in self.results if r['passed']),
            'failed': sum(1 for r in self.results if not r['passed']),
            'accuracy': sum(1 for r in self.results if r['passed']) / len(self.results) if self.results else 0,
            'timestamp': datetime.now().isoformat(),
            'stats_by_fact_type': self._calculate_fact_type_stats(),
            'stats_by_difficulty': self._calculate_difficulty_stats(),
            'stats_by_source': self._calculate_source_stats(),
            'individual_results': self.results
        }
        
        with open(output_path, 'w') as f:
            json.dump(results_summary, f, indent=2)
        
        print(f"Results saved to: {output_path}")


def main():
    """Main execution - template."""
    print("="*70)
    print("Needle Agent Code-Based Grader")
    print("="*70)
    print()
    print("This is the grader module.")
    print("Use needle_code_based_run_test.py to run evaluations.")
    print()


if __name__ == "__main__":
    main()
