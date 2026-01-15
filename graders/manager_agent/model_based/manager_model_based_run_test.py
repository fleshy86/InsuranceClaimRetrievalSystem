"""
Test Runner for Manager Agent Model-Based Evaluation
=====================================================
Runs model-based evaluation using LLM-as-judge approach.

Usage (from project root):
    python graders/manager_agent/run_manager_model_based_test.py

Requirements:
    - agents/manager_agent.py 
    - manager_model_based_queries.json (in same directory)
    - manager_model_based_grader.py (in same directory)
    - OpenAI API key in .env file
    
Note: This will make API calls to gpt-4o for judging (costs apply)
"""

import sys
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path for imports
import os
project_root = Path(os.getcwd())  # Current working directory (where you run from)
sys.path.insert(0, str(project_root))

# Import Manager Agent
from agents.manager_agent import ManagerAgent

# Import grader
from manager_model_based_grader import ManagerModelBasedGrader


def run_manager_model_based_evaluation():
    """
    Run model-based evaluation for Manager Agent using LLM-as-judge.
    """
    
    print("="*70)
    print("MANAGER AGENT - MODEL-BASED EVALUATION (LLM-as-Judge)")
    print("="*70)
    print()
    print("⚠️  Note: This evaluation uses gpt-4o as judge")
    print("   API costs will apply (~15 queries)")
    print()
    
    # Load environment variables
    load_dotenv()
    print("✓ Environment loaded (.env)")
    
    # Initialize Manager Agent
    try:
        manager = ManagerAgent(model="gpt-4o-mini", memory_client=None)
        print("✓ Manager Agent initialized (gpt-4o-mini)")
    except Exception as e:
        print(f"✗ Failed to initialize Manager Agent: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    print()
    
    # Wrapper function for Manager's routing decision
    def get_manager_routing_decision(query: str) -> dict:
        """
        Get Manager's routing decision for evaluation.
        """
        classification = manager.classify_query(query)
        
        agent_mapping = {
            "memory": "memory_tool",
            "summary": "summary",
            "needle": "needle"
        }
        
        return {
            'query': query,
            'query_type': classification['query_type'],
            'agent_used': agent_mapping[classification['query_type']],
            'answer': f"Routed to {classification['query_type']} (evaluation mode)",
            'reasoning': classification['reasoning'],
            'confidence': classification['confidence']
        }
    
    # Initialize grader
    queries_file = 'manager_model_based_queries.json'
    
    try:
        grader = ManagerModelBasedGrader(
            queries_file=queries_file,
            judge_model="gpt-4o",
            pass_threshold=0.6
        )
        print(f"✓ Loaded {len(grader.queries)} test queries")
        print()
    except FileNotFoundError:
        print(f"✗ Could not find {queries_file}")
        return None
    except Exception as e:
        print(f"✗ Failed to initialize grader: {e}")
        return None
    
    # Run evaluation
    print("Starting model-based evaluation...")
    print("(This may take a few minutes due to LLM judge calls)")
    print()
    
    results = grader.run_evaluation(get_manager_routing_decision)
    
    # Save results
    results_dir = project_root / 'graders' / 'manager_agent' / 'model_based' / 'results'
    results_dir.mkdir(parents=True, exist_ok=True)
    output_file = results_dir / 'manager_model_based_results.json'
    
    grader.save_results(str(output_file))
    
    print()
    print("="*70)
    print("EVALUATION COMPLETE")
    print("="*70)
    
    return results


if __name__ == "__main__":
    # Run the evaluation
    results = run_manager_model_based_evaluation()
    
    if results:
        print(f"\n✓ Evaluation completed successfully!")
        print(f"  Average Score: {results['average_score']:.3f}")
        print(f"  Pass Rate: {results['pass_rate']:.1f}%")
        print(f"  Passed: {results['passed']}/{results['total_queries']}")
        print()
        print(f"  Score Breakdown:")
        print(f"    Routing Correctness: {results['avg_routing_correctness']:.3f}")
        print(f"    Reasoning Quality: {results['avg_reasoning_quality']:.3f}")
        print(f"    Confidence Appropriateness: {results['avg_confidence_appropriateness']:.3f}")
        print()
        print(f"  Results saved to: graders/manager_agent/results/manager_model_based_results.json")
    else:
        print(f"\n✗ Evaluation failed to complete")
        sys.exit(1)
