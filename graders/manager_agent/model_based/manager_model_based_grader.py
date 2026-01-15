"""
Manager Agent - Model-Based Grader
===================================
Evaluates Manager Agent routing quality using LLM-as-judge approach.

Evaluation Criteria:
--------------------
1. Routing Correctness (0-1): Is the routing decision appropriate?
2. Reasoning Quality (0-1): Is the explanation clear and logical?
3. Confidence Appropriateness (0-1): Is the confidence level justified?

Overall Score: Average of 3 criteria
Pass Threshold: 0.6 (60%)

Usage:
------
    from graders.manager_agent.manager_model_based_grader import ManagerModelBasedGrader
    
    grader = ManagerModelBasedGrader(queries_file, judge_model="gpt-4o")
    results = grader.run_evaluation(manager.route_query)
    grader.save_results('results.json')
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Callable
from llama_index.llms.openai import OpenAI


class ManagerModelBasedGrader:
    """Model-based grader for Manager Agent using LLM-as-judge."""
    
    def __init__(self, queries_file: str, judge_model: str = "gpt-4o", pass_threshold: float = 0.6):
        """
        Initialize grader.
        
        Args:
            queries_file: Path to JSON file with test queries
            judge_model: LLM model to use as judge (default: gpt-4o)
            pass_threshold: Minimum score to pass (default: 0.6)
        """
        self.queries_file = self._resolve_queries_path(queries_file)
        self.queries = self._load_queries()
        self.judge_model = judge_model
        self.judge_llm = OpenAI(model=judge_model, temperature=0)
        self.pass_threshold = pass_threshold
        self.results = []
        
        print(f"✓ Model-Based Grader initialized")
        print(f"  Judge Model: {judge_model}")
        print(f"  Pass Threshold: {pass_threshold}")
    
    def _resolve_queries_path(self, queries_file: str) -> Path:
        """Resolve queries file path flexibly."""
        path = Path(queries_file)
        
        if path.is_absolute() and path.exists():
            return path
        
        if path.exists():
            return path
        
        grader_dir = Path(__file__).parent
        alternate_path = grader_dir / path
        if alternate_path.exists():
            return alternate_path
        
        return path
    
    def _load_queries(self) -> List[Dict[str, Any]]:
        """Load test queries from JSON file."""
        with open(self.queries_file, 'r') as f:
            data = json.load(f)
        return data['queries']
    
    def evaluate_routing(self, query_data: Dict[str, Any], manager_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use LLM judge to evaluate Manager's routing decision.
        
        Args:
            query_data: Query metadata from test suite
            manager_response: Manager Agent's routing response
            
        Returns:
            Evaluation scores dictionary
        """
        # Build judge prompt
        judge_prompt = f"""You are evaluating a Manager Agent's routing decision for an insurance claim retrieval system.

The Manager Agent routes queries to specialized agents:
- NEEDLE Agent: For specific facts, exact values, precise details
- SUMMARY Agent: For overviews, timelines, narratives, general information
- MEMORY Tool: For storing/retrieving user notes and annotations

QUERY: "{query_data['query']}"

MANAGER'S DECISION:
- Routed to: {manager_response.get('agent_used', 'Unknown')}
- Query Type: {manager_response.get('query_type', 'Unknown')}
- Reasoning: {manager_response.get('reasoning', 'No reasoning provided')}
- Confidence: {manager_response.get('confidence', 'Not specified')}

EXPECTED ROUTING: {query_data['expected_agent']}
RATIONALE: {query_data['rationale']}

Evaluate on a 0-1 scale (0 = poor, 1 = excellent):

1. ROUTING CORRECTNESS (0-1):
   - Is the routing decision appropriate for this query?
   - Does it make sense given the query intent?
   - Note: Accept reasonable alternatives if well-justified
   
2. REASONING QUALITY (0-1):
   - Is the reasoning clear and logical?
   - Does it explain WHY this routing was chosen?
   - Is the explanation specific to this query?

3. CONFIDENCE APPROPRIATENESS (0-1):
   - Is the confidence level (High/Medium/Low) justified?
   - Does it match the query ambiguity?
   - High confidence for clear queries, lower for ambiguous ones

Respond in this EXACT format:
ROUTING_CORRECTNESS: [score 0-1]
REASONING_QUALITY: [score 0-1]
CONFIDENCE_APPROPRIATENESS: [score 0-1]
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
                'routing_correctness': 0.0,
                'reasoning_quality': 0.0,
                'confidence_appropriateness': 0.0,
                'overall_score': 0.0,
                'judge_explanation': f"Judge evaluation failed: {str(e)}",
                'error': str(e)
            }
        
        return scores
    
    def _parse_judge_response(self, response_text: str) -> Dict[str, float]:
        """Parse judge's response to extract scores."""
        scores = {
            'routing_correctness': 0.5,  # Default middle values
            'reasoning_quality': 0.5,
            'confidence_appropriateness': 0.5
        }
        
        lines = response_text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            
            if line.startswith('ROUTING_CORRECTNESS:'):
                try:
                    scores['routing_correctness'] = float(line.split(':')[1].strip())
                except:
                    pass
            
            elif line.startswith('REASONING_QUALITY:'):
                try:
                    scores['reasoning_quality'] = float(line.split(':')[1].strip())
                except:
                    pass
            
            elif line.startswith('CONFIDENCE_APPROPRIATENESS:'):
                try:
                    scores['confidence_appropriateness'] = float(line.split(':')[1].strip())
                except:
                    pass
        
        # Calculate overall score (average of 3 criteria)
        scores['overall_score'] = (
            scores['routing_correctness'] + 
            scores['reasoning_quality'] + 
            scores['confidence_appropriateness']
        ) / 3.0
        
        return scores
    
    def _extract_explanation(self, response_text: str) -> str:
        """Extract judge's explanation from response."""
        lines = response_text.strip().split('\n')
        
        for i, line in enumerate(lines):
            if line.strip().startswith('EXPLANATION:'):
                # Get explanation (might be multi-line)
                explanation_lines = [line.split(':', 1)[1].strip()]
                # Add subsequent lines until we hit another field or end
                for next_line in lines[i+1:]:
                    if ':' in next_line and next_line.split(':')[0].isupper():
                        break
                    explanation_lines.append(next_line.strip())
                return ' '.join(explanation_lines)
        
        return "No explanation provided"
    
    def evaluate_query(self, query_data: Dict[str, Any], manager_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate a single query.
        
        Args:
            query_data: Query metadata from test suite
            manager_response: Response from Manager Agent
            
        Returns:
            Complete evaluation result
        """
        scores = self.evaluate_routing(query_data, manager_response)
        
        passed = scores['overall_score'] >= self.pass_threshold
        
        result = {
            'query_id': query_data['id'],
            'query': query_data['query'],
            'expected_agent': query_data['expected_agent'],
            'actual_agent': manager_response.get('agent_used', 'Unknown'),
            'category': query_data['category'],
            'difficulty': query_data['difficulty'],
            'routing_correctness': scores['routing_correctness'],
            'reasoning_quality': scores['reasoning_quality'],
            'confidence_appropriateness': scores['confidence_appropriateness'],
            'overall_score': scores['overall_score'],
            'passed': passed,
            'manager_reasoning': manager_response.get('reasoning', 'No reasoning'),
            'manager_confidence': manager_response.get('confidence', 'Not specified'),
            'judge_explanation': scores['judge_explanation'],
            'error': scores.get('error'),
            'timestamp': datetime.now().isoformat()
        }
        
        return result
    
    def run_evaluation(self, get_manager_response_func: Callable[[str], Dict[str, Any]]) -> Dict[str, Any]:
        """
        Run evaluation on all queries.
        
        Args:
            get_manager_response_func: Function that takes query string and returns Manager response
            
        Returns:
            Complete evaluation results
        """
        print("="*70)
        print("MANAGER AGENT - MODEL-BASED EVALUATION (LLM-as-Judge)")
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
            print(f"  Expected: {query_data['expected_agent']}")
            
            try:
                # Get Manager response
                manager_response = get_manager_response_func(query_data['query'])
                
                # Evaluate with judge
                result = self.evaluate_query(query_data, manager_response)
                self.results.append(result)
                
                # Print result
                actual = result['actual_agent']
                score = result['overall_score']
                total_score += score
                
                print(f"  Actual: {actual}")
                print(f"  Score: {score:.3f} ", end="")
                
                if result['passed']:
                    print(f"✓ PASS")
                    passed_count += 1
                else:
                    print(f"✗ FAIL")
                    failed_count += 1
                
                print(f"  └─ Routing: {result['routing_correctness']:.2f} | "
                      f"Reasoning: {result['reasoning_quality']:.2f} | "
                      f"Confidence: {result['confidence_appropriateness']:.2f}")
                
            except Exception as e:
                print(f"  ✗ ERROR: {str(e)}")
                self.results.append({
                    'query_id': query_data['id'],
                    'query': query_data['query'],
                    'expected_agent': query_data['expected_agent'],
                    'actual_agent': None,
                    'category': query_data['category'],
                    'difficulty': query_data['difficulty'],
                    'routing_correctness': 0.0,
                    'reasoning_quality': 0.0,
                    'confidence_appropriateness': 0.0,
                    'overall_score': 0.0,
                    'passed': False,
                    'manager_reasoning': None,
                    'manager_confidence': None,
                    'judge_explanation': None,
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
                failed_count += 1
            
            print()
        
        # Calculate statistics
        avg_score = total_score / len(self.queries) if self.queries else 0
        pass_rate = passed_count / len(self.queries) if self.queries else 0
        
        # Calculate per-criteria averages
        avg_routing = sum(r['routing_correctness'] for r in self.results) / len(self.results) if self.results else 0
        avg_reasoning = sum(r['reasoning_quality'] for r in self.results) / len(self.results) if self.results else 0
        avg_confidence = sum(r['confidence_appropriateness'] for r in self.results) / len(self.results) if self.results else 0
        
        # Statistics by category
        stats_by_category = self._calculate_category_stats()
        
        # Statistics by difficulty
        stats_by_difficulty = self._calculate_difficulty_stats()
        
        results_summary = {
            'evaluation_type': 'model_based',
            'agent': 'manager',
            'judge_model': self.judge_model,
            'pass_threshold': self.pass_threshold,
            'total_queries': len(self.queries),
            'passed': passed_count,
            'failed': failed_count,
            'pass_rate': pass_rate * 100,
            'average_score': avg_score,
            'avg_routing_correctness': avg_routing,
            'avg_reasoning_quality': avg_reasoning,
            'avg_confidence_appropriateness': avg_confidence,
            'timestamp': datetime.now().isoformat(),
            'stats_by_category': stats_by_category,
            'stats_by_difficulty': stats_by_difficulty,
            'individual_results': self.results
        }
        
        self._print_summary(results_summary)
        
        return results_summary
    
    def _calculate_category_stats(self) -> Dict[str, Any]:
        """Calculate statistics by category."""
        categories = {}
        
        for result in self.results:
            cat = result['category']
            if cat not in categories:
                categories[cat] = {
                    'total': 0, 
                    'passed': 0, 
                    'failed': 0,
                    'total_score': 0.0
                }
            
            categories[cat]['total'] += 1
            categories[cat]['total_score'] += result['overall_score']
            
            if result['passed']:
                categories[cat]['passed'] += 1
            else:
                categories[cat]['failed'] += 1
        
        # Add averages
        for cat in categories:
            total = categories[cat]['total']
            categories[cat]['pass_rate'] = categories[cat]['passed'] / total if total > 0 else 0
            categories[cat]['avg_score'] = categories[cat]['total_score'] / total if total > 0 else 0
        
        return categories
    
    def _calculate_difficulty_stats(self) -> Dict[str, Any]:
        """Calculate statistics by difficulty."""
        difficulties = {}
        
        for result in self.results:
            diff = result['difficulty']
            if diff not in difficulties:
                difficulties[diff] = {
                    'total': 0,
                    'passed': 0,
                    'failed': 0,
                    'total_score': 0.0
                }
            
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
        print(f"  Routing Correctness: {results['avg_routing_correctness']:.3f}")
        print(f"  Reasoning Quality: {results['avg_reasoning_quality']:.3f}")
        print(f"  Confidence Appropriateness: {results['avg_confidence_appropriateness']:.3f}")
        print()
        
        print("By Category:")
        for cat, stats in results['stats_by_category'].items():
            print(f"  {cat.upper()}: {stats['passed']}/{stats['total']} "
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
            'agent': 'manager',
            'judge_model': self.judge_model,
            'pass_threshold': self.pass_threshold,
            'total_queries': len(self.queries),
            'passed': sum(1 for r in self.results if r['passed']),
            'failed': sum(1 for r in self.results if not r['passed']),
            'pass_rate': sum(1 for r in self.results if r['passed']) / len(self.results) * 100 if self.results else 0,
            'average_score': sum(r['overall_score'] for r in self.results) / len(self.results) if self.results else 0,
            'avg_routing_correctness': sum(r['routing_correctness'] for r in self.results) / len(self.results) if self.results else 0,
            'avg_reasoning_quality': sum(r['reasoning_quality'] for r in self.results) / len(self.results) if self.results else 0,
            'avg_confidence_appropriateness': sum(r['confidence_appropriateness'] for r in self.results) / len(self.results) if self.results else 0,
            'timestamp': datetime.now().isoformat(),
            'stats_by_category': self._calculate_category_stats(),
            'stats_by_difficulty': self._calculate_difficulty_stats(),
            'individual_results': self.results
        }
        
        with open(output_path, 'w') as f:
            json.dump(results_summary, f, indent=2)
        
        print(f"Results saved to: {output_path}")


def main():
    """Main execution - template."""
    print("="*70)
    print("Manager Agent Model-Based Grader")
    print("="*70)
    print()
    print("This is the grader module.")
    print("Use run_manager_model_based_test.py to run evaluations.")
    print()


if __name__ == "__main__":
    main()
