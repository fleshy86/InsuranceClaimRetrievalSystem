"""
Test Runner for Needle Agent Model-Based Evaluation
====================================================
Runs model-based evaluation using LLM-as-judge approach.

Usage (from project root):
    python graders/needle_agent/model_based/needle_model_based_run_test.py

Requirements:
    - agents/needle_agent.py 
    - needle_model_based_queries.json (in same directory)
    - needle_model_based_grader.py (in same directory)
    - OpenAI API key in .env file
    - Pre-built hierarchical index in storage/hierarchical_index/
    
Note: This will make API calls to gpt-4o for judging (costs apply)
"""

import sys
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
import os
project_root = Path(os.getcwd())
sys.path.insert(0, str(project_root))

from agents.needle_agent import NeedleAgent
from needle_model_based_grader import NeedleModelBasedGrader


def run_needle_model_based_evaluation():
    """
    Run model-based evaluation for Needle Agent using LLM-as-judge.
    """
    
    print("="*70)
    print("NEEDLE AGENT - MODEL-BASED EVALUATION (LLM-as-Judge)")
    print("="*70)
    print()
    print("⚠️  Note: This evaluation uses gpt-4o as judge")
    print("   API costs will apply (~15 queries)")
    print()
    
    # Load environment
    load_dotenv()
    print("✓ Environment loaded (.env)")
    
    # Initialize Needle Agent
    try:
        storage_dir = project_root / 'storage' / 'hierarchical_index'
        
        if not storage_dir.exists():
            print(f"✗ Hierarchical index not found at: {storage_dir}")
            print("  Please build the index first.")
            return None
        
        needle = NeedleAgent(
            storage_dir=str(storage_dir),
            similarity_top_k=6,
            merge_threshold=0.5
        )
        print("✓ Needle Agent initialized")
    except Exception as e:
        print(f"✗ Failed to initialize Needle Agent: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    print()
    
    # Wrapper function for Needle's answer
    def get_needle_response(query: str) -> str:
        """Get Needle's answer to the query."""
        try:
            answer = needle.answer(query)
            return answer
        except Exception as e:
            return f"Error: {str(e)}"
    
    # Initialize grader
    queries_file = 'needle_model_based_queries.json'
    
    try:
        grader = NeedleModelBasedGrader(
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
    
    results = grader.run_evaluation(get_needle_response)
    
    # Save results
    results_dir = project_root / 'graders' / 'needle_agent' / 'model_based' / 'results'
    results_dir.mkdir(parents=True, exist_ok=True)
    output_file = results_dir / 'needle_model_based_results.json'
    
    grader.save_results(str(output_file))
    
    print()
    print("="*70)
    print("EVALUATION COMPLETE")
    print("="*70)
    
    return results


if __name__ == "__main__":
    # Run the evaluation
    results = run_needle_model_based_evaluation()
    
    if results:
        print(f"\n✓ Evaluation completed successfully!")
        print(f"  Average Score: {results['average_score']:.3f}")
        print(f"  Pass Rate: {results['pass_rate']:.1f}%")
        print(f"  Passed: {results['passed']}/{results['total_queries']}")
        print()
        print(f"  Score Breakdown:")
        print(f"    Factual Accuracy: {results['avg_factual_accuracy']:.3f}")
        print(f"    Completeness: {results['avg_completeness']:.3f}")
        print(f"    Precision: {results['avg_precision']:.3f}")
        print()
        print(f"  Results saved to: graders/needle_agent/model_based/results/needle_model_based_results.json")
    else:
        print(f"\n✗ Evaluation failed to complete")
        sys.exit(1)
