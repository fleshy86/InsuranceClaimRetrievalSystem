"""
Needle Agent - Model-Based Grader
==================================
Evaluates Needle Agent factual retrieval quality using LLM-as-judge approach.

Evaluation Criteria:
--------------------
1. Factual Accuracy (0-1): Is the retrieved fact correct?
2. Completeness (0-1): Does the answer include all necessary details?
3. Precision (0-1): Is the answer specific and exact (not vague)?

Overall Score: Average of 3 criteria
Pass Threshold: 0.6 (60%)

Usage:
------
    from needle_agent.model_based.needle_model_based_grader import NeedleModelBasedGrader
    
    grader = NeedleModelBasedGrader('needle_model_based_queries.json', judge_model="gpt-4o")
    results = grader.run_evaluation(needle.answer)
    grader.save_results('results.json')
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Callable
from llama_index.llms.openai import OpenAI


class NeedleModelBasedGrader:
    """Model-based grader for Needle Agent using LLM-as-judge."""
    
    def __init__(self, queries_file: str, judge_model: str = "gpt-4o", pass_threshold: float = 0.6):
        """
        Initialize grader.
        
        Args:
            queries_file: Path to JSON file with test queries
            judge_model: LLM model to use as judge (default: gpt-4o)
            pass_threshold: Minimum score to pass (default: 0.6)
        """
        # Simple path resolution
        queries_path = Path(queries_file)
        if not queries_path.is_absolute():
            queries_path = Path(__file__).parent / queries_file
        
        self.queries_file = queries_path
        self.queries = self._load_queries()
        self.judge_model = judge_model
        self.judge_llm = OpenAI(model=judge_model, temperature=0)
        self.pass_threshold = pass_threshold
        self.results = []
        
        print(f"✓ Model-Based Grader initialized")
        print(f"  Judge Model: {judge_model}")
        print(f"  Pass Threshold: {pass_threshold}")
    
    def _load_queries(self) -> List[Dict[str, Any]]:
        """Load test queries from JSON file."""
        with open(self.queries_file, 'r') as f:
            data = json.load(f)
        return data['queries']
    
    def evaluate_answer(self, query_data: Dict[str, Any], needle_answer: str) -> Dict[str, Any]:
        """
        Use LLM judge to evaluate Needle's factual answer.
        
        Args:
            query_data: Query metadata from test suite
            needle_answer: Needle Agent's answer
            
        Returns:
            Evaluation scores dictionary
        """
        # Build judge prompt
        judge_prompt = f"""You are evaluating a Needle Agent's factual retrieval accuracy for an insurance claim system.

The Needle Agent specializes in finding specific facts and precise details from documents.

QUERY: "{query_data['query']}"

EXPECTED ANSWER: {query_data['expected_answer']}
{f"ALTERNATIVE VALID ANSWERS: {', '.join(query_data.get('alternative_answers', []))}" if query_data.get('alternative_answers') else ""}

NEEDLE AGENT'S ANSWER: {needle_answer}

Evaluate on a 0-1 scale (0 = incorrect/poor, 1 = perfect):

1. FACTUAL ACCURACY (0-1):
   - Is the core fact correct?
   - Does it match the expected answer (semantically, not necessarily word-for-word)?
   - Accept alternative formats if they convey the same information
   - Examples: "$500" vs "500 dollars" are equivalent
   - Examples: "S13.4XXA" vs "ICD-10 code S13.4XXA" are equivalent

2. COMPLETENESS (0-1):
   - Does the answer include all necessary details?
   - For compound queries, are all parts answered?
   - For measurements, is the unit included or clear?
   - Missing context that doesn't affect correctness = minor deduction only

3. PRECISION (0-1):
   - Is the answer specific and exact?
   - Avoid vague terms like "approximately", "around", "several"
   - For numbers: exact values preferred over ranges
   - For identifiers: complete codes/numbers required

IMPORTANT SCORING GUIDELINES:
- If the core fact is CORRECT (even with different wording/format): Factual Accuracy ≥ 0.8
- If the core fact is WRONG or missing: Factual Accuracy ≤ 0.3
- Semantic equivalence matters more than exact string matching
- Minor formatting differences should not significantly lower scores

Respond in this EXACT format:
FACTUAL_ACCURACY: [score 0-1]
COMPLETENESS: [score 0-1]
PRECISION: [score 0-1]
EXPLANATION: [Brief explanation of scores]"""

        # Get judge evaluation
        try:
            response = self.judge_llm.complete(judge_prompt)
            scores = self._parse_judge_response(response.text)
            scores['judge_explanation'] = self._extract_explanation(response.text)
            scores['error'] = None
            
        except Exception as e:
            # Fallback scores if judge fails
            scores = {
                'factual_accuracy': 0.0,
                'completeness': 0.0,
                'precision': 0.0,
                'overall_score': 0.0,
                'judge_explanation': f"Judge evaluation failed: {str(e)}",
                'error': str(e)
            }
        
        return scores
    
    def _parse_judge_response(self, response_text: str) -> Dict[str, float]:
        """Parse judge's response to extract scores."""
        scores = {
            'factual_accuracy': 0.5,
            'completeness': 0.5,
            'precision': 0.5
        }
        
        lines = response_text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            
            if line.startswith('FACTUAL_ACCURACY:'):
                try:
                    scores['factual_accuracy'] = float(line.split(':')[1].strip())
                except:
                    pass
            
            elif line.startswith('COMPLETENESS:'):
                try:
                    scores['completeness'] = float(line.split(':')[1].strip())
                except:
                    pass
            
            elif line.startswith('PRECISION:'):
                try:
                    scores['precision'] = float(line.split(':')[1].strip())
                except:
                    pass
        
        # Calculate overall score
        scores['overall_score'] = (
            scores['factual_accuracy'] + 
            scores['completeness'] + 
            scores['precision']
        ) / 3.0
        
        return scores
    
    def _extract_explanation(self, response_text: str) -> str:
        """Extract judge's explanation from response."""
        lines = response_text.strip().split('\n')
        
        for i, line in enumerate(lines):
            if line.strip().startswith('EXPLANATION:'):
                explanation_lines = [line.split(':', 1)[1].strip()]
                for next_line in lines[i+1:]:
                    if ':' in next_line and next_line.split(':')[0].isupper():
                        break
                    explanation_lines.append(next_line.strip())
                return ' '.join(explanation_lines)
        
        return "No explanation provided"
    
    def evaluate_query(self, query_data: Dict[str, Any], needle_answer: str) -> Dict[str, Any]:
        """
        Evaluate a single query.
        
        Args:
            query_data: Query metadata from test suite
            needle_answer: Answer from Needle Agent
            
        Returns:
            Complete evaluation result
        """
        scores = self.evaluate_answer(query_data, needle_answer)
        
        passed = scores['overall_score'] >= self.pass_threshold
        
        result = {
            'query_id': query_data['id'],
            'query': query_data['query'],
            'expected_answer': query_data['expected_answer'],
            'actual_answer': needle_answer,
            'fact_type': query_data['fact_type'],
            'difficulty': query_data['difficulty'],
            'factual_accuracy': scores['factual_accuracy'],
            'completeness': scores['completeness'],
            'precision': scores['precision'],
            'overall_score': scores['overall_score'],
            'passed': passed,
            'judge_explanation': scores['judge_explanation'],
            'error': scores.get('error'),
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
        print("NEEDLE AGENT - MODEL-BASED EVALUATION (LLM-as-Judge)")
        print("="*70)
        print(f"Total queries: {len(self.queries)}")
        print(f"Judge model: {self.judge_model}")
        print(f"Pass threshold: {self.pass_threshold}")
        print()
        
        passed_count = 0
        failed_count = 0
        total_score = 0.0
        
        for i, query_data in enumerate(self.queries, 1):
            print(f"[{i}/{len(self.queries)}] Evaluating: {query_data['id']}")
            print(f"  Query: {query_data['query']}")
            print(f"  Expected: {query_data['expected_answer']}")
            
            try:
                # Get Needle response
                needle_answer = get_needle_response_func(query_data['query'])
                
                # Evaluate with judge
                result = self.evaluate_query(query_data, needle_answer)
                self.results.append(result)
                
                # Print result
                score = result['overall_score']
                total_score += score
                
                print(f"  Got: {needle_answer[:80]}{'...' if len(needle_answer) > 80 else ''}")
                print(f"  Score: {score:.3f} ", end="")
                
                if result['passed']:
                    print(f"✓ PASS")
                    passed_count += 1
                else:
                    print(f"✗ FAIL")
                    failed_count += 1
                
                print(f"  └─ Accuracy: {result['factual_accuracy']:.2f} | "
                      f"Completeness: {result['completeness']:.2f} | "
                      f"Precision: {result['precision']:.2f}")
                
            except Exception as e:
                print(f"  ✗ ERROR: {str(e)}")
                self.results.append({
                    'query_id': query_data['id'],
                    'query': query_data['query'],
                    'expected_answer': query_data['expected_answer'],
                    'actual_answer': None,
                    'fact_type': query_data['fact_type'],
                    'difficulty': query_data['difficulty'],
                    'factual_accuracy': 0.0,
                    'completeness': 0.0,
                    'precision': 0.0,
                    'overall_score': 0.0,
                    'passed': False,
                    'judge_explanation': None,
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
                failed_count += 1
            
            print()
        
        # Calculate statistics
        avg_score = total_score / len(self.queries) if self.queries else 0
        pass_rate = passed_count / len(self.queries) if self.queries else 0
        
        # Per-criteria averages
        avg_accuracy = sum(r['factual_accuracy'] for r in self.results) / len(self.results) if self.results else 0
        avg_completeness = sum(r['completeness'] for r in self.results) / len(self.results) if self.results else 0
        avg_precision = sum(r['precision'] for r in self.results) / len(self.results) if self.results else 0
        
        # Statistics by fact type
        stats_by_fact_type = self._calculate_fact_type_stats()
        
        # Statistics by difficulty
        stats_by_difficulty = self._calculate_difficulty_stats()
        
        results_summary = {
            'evaluation_type': 'model_based',
            'agent': 'needle',
            'judge_model': self.judge_model,
            'pass_threshold': self.pass_threshold,
            'total_queries': len(self.queries),
            'passed': passed_count,
            'failed': failed_count,
            'pass_rate': pass_rate * 100,
            'average_score': avg_score,
            'avg_factual_accuracy': avg_accuracy,
            'avg_completeness': avg_completeness,
            'avg_precision': avg_precision,
            'timestamp': datetime.now().isoformat(),
            'stats_by_fact_type': stats_by_fact_type,
            'stats_by_difficulty': stats_by_difficulty,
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
                fact_types[ft] = {'total': 0, 'passed': 0, 'failed': 0, 'total_score': 0.0}
            
            fact_types[ft]['total'] += 1
            fact_types[ft]['total_score'] += result['overall_score']
            
            if result['passed']:
                fact_types[ft]['passed'] += 1
            else:
                fact_types[ft]['failed'] += 1
        
        # Add averages
        for ft in fact_types:
            total = fact_types[ft]['total']
            fact_types[ft]['pass_rate'] = fact_types[ft]['passed'] / total if total > 0 else 0
            fact_types[ft]['avg_score'] = fact_types[ft]['total_score'] / total if total > 0 else 0
        
        return fact_types
    
    def _calculate_difficulty_stats(self) -> Dict[str, Any]:
        """Calculate statistics by difficulty."""
        difficulties = {}
        
        for result in self.results:
            diff = result['difficulty']
            if diff not in difficulties:
                difficulties[diff] = {'total': 0, 'passed': 0, 'failed': 0, 'total_score': 0.0}
            
            difficulties[diff]['total'] += 1
            difficulties[diff]['total_score'] += result['overall_score']
            
            if result['passed']:
                difficulties[diff]['passed'] += 1
            else:
                difficulties[diff]['failed'] += 1
        
        # Add averages
        for diff in difficulties:
            total = difficulties[diff]['total']
            difficulties[diff]['pass_rate'] = difficulties[diff]['passed'] / total if total > 0 else 0
            difficulties[diff]['avg_score'] = difficulties[diff]['total_score'] / total if total > 0 else 0
        
        return difficulties
    
    def _print_summary(self, results: Dict[str, Any]):
        """Print evaluation summary."""
        print("="*70)
        print("EVALUATION SUMMARY")
        print("="*70)
        print(f"Total Queries: {results['total_queries']}")
        print(f"Passed: {results['passed']} ({results['pass_rate']:.1f}%)")
        print(f"Failed: {results['failed']}")
        print(f"Average Score: {results['average_score']:.3f}")
        print()
        print("Score Breakdown:")
        print(f"  Factual Accuracy: {results['avg_factual_accuracy']:.3f}")
        print(f"  Completeness: {results['avg_completeness']:.3f}")
        print(f"  Precision: {results['avg_precision']:.3f}")
        print()
        
        print("By Fact Type:")
        for ft, stats in results['stats_by_fact_type'].items():
            print(f"  {ft}: {stats['passed']}/{stats['total']} "
                  f"({stats['pass_rate']*100:.1f}%) | "
                  f"Avg: {stats['avg_score']:.3f}")
        print()
        
        print("By Difficulty:")
        for diff, stats in results['stats_by_difficulty'].items():
            print(f"  {diff.capitalize()}: {stats['passed']}/{stats['total']} "
                  f"({stats['pass_rate']*100:.1f}%) | "
                  f"Avg: {stats['avg_score']:.3f}")
        print()
    
    def save_results(self, output_file: str):
        """Save results to JSON file."""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        results_summary = {
            'evaluation_type': 'model_based',
            'agent': 'needle',
            'judge_model': self.judge_model,
            'pass_threshold': self.pass_threshold,
            'total_queries': len(self.queries),
            'passed': sum(1 for r in self.results if r['passed']),
            'failed': sum(1 for r in self.results if not r['passed']),
            'pass_rate': sum(1 for r in self.results if r['passed']) / len(self.results) * 100 if self.results else 0,
            'average_score': sum(r['overall_score'] for r in self.results) / len(self.results) if self.results else 0,
            'avg_factual_accuracy': sum(r['factual_accuracy'] for r in self.results) / len(self.results) if self.results else 0,
            'avg_completeness': sum(r['completeness'] for r in self.results) / len(self.results) if self.results else 0,
            'avg_precision': sum(r['precision'] for r in self.results) / len(self.results) if self.results else 0,
            'timestamp': datetime.now().isoformat(),
            'stats_by_fact_type': self._calculate_fact_type_stats(),
            'stats_by_difficulty': self._calculate_difficulty_stats(),
            'individual_results': self.results
        }
        
        with open(output_path, 'w') as f:
            json.dump(results_summary, f, indent=2)
        
        print(f"Results saved to: {output_path}")


def main():
    """Main execution - template."""
    print("="*70)
    print("Needle Agent Model-Based Grader")
    print("="*70)
    print()
    print("This is the grader module.")
    print("Use needle_model_based_run_test.py to run evaluations.")
    print()


if __name__ == "__main__":
    main()
