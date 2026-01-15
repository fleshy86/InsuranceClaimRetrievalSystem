"""
Test Runner for Needle Agent Code-Based Evaluation
===================================================
Runs code-based evaluation using the actual Needle Agent.

Usage (from project root):
    python graders/needle_agent/code_based/needle_code_based_run_test.py

Requirements:
    - agents/needle_agent.py 
    - needle_code_based_queries.json (in same directory)
    - needle_code_based_grader.py (in same directory)
    - OpenAI API key in .env file
    - Pre-built hierarchical index in storage/hierarchical_index/
"""

import sys
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
import os
project_root = Path(os.getcwd())
sys.path.insert(0, str(project_root))

from agents.needle_agent import NeedleAgent
from needle_code_based_grader import NeedleCodeBasedGrader


def run_needle_code_based_evaluation():
    """
    Run code-based evaluation for Needle Agent.
    """
    
    print("="*70)
    print("NEEDLE AGENT - CODE-BASED EVALUATION")
    print("="*70)
    print()
    
    # Load environment
    load_dotenv()
    print("✓ Environment loaded (.env)")
    
    # Initialize Needle Agent
    try:
        # Needle agent needs the hierarchical index storage directory
        storage_dir = project_root / 'storage' / 'hierarchical_index'
        
        if not storage_dir.exists():
            print(f"✗ Hierarchical index not found at: {storage_dir}")
            print("  Please build the index first using your indexing scripts.")
            return None
        
        needle = NeedleAgent(
            storage_dir=str(storage_dir),
            similarity_top_k=6,
            merge_threshold=0.5
        )
        print("✓ Needle Agent initialized")
        print(f"  Index loaded from: {storage_dir}")
    except Exception as e:
        print(f"✗ Failed to initialize Needle Agent: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    print()
    
    # Wrapper function for Needle's answer method
    def get_needle_response(query: str) -> str:
        """
        Get Needle's answer to the query.
        
        Args:
            query: User query
            
        Returns:
            Needle agent's answer string
        """
        try:
            answer = needle.answer(query)
            return answer
        except Exception as e:
            return f"Error: {str(e)}"
    
    # Initialize grader
    queries_file = 'needle_code_based_queries.json'
    
    try:
        grader = NeedleCodeBasedGrader(queries_file=queries_file)
        print(f"✓ Loaded {len(grader.queries)} test queries")
        print()
    except FileNotFoundError:
        print(f"✗ Could not find {queries_file}")
        print("  Make sure the file is in the same directory as this script.")
        return None
    except Exception as e:
        print(f"✗ Failed to initialize grader: {e}")
        return None
    
    # Run evaluation
    print("Starting evaluation...")
    print()
    
    results = grader.run_evaluation(get_needle_response)
    
    # Save results
    results_dir = project_root / 'graders' / 'needle_agent' / 'code_based' / 'results'
    results_dir.mkdir(parents=True, exist_ok=True)
    output_file = results_dir / 'needle_code_based_results.json'
    
    grader.save_results(str(output_file))
    
    print()
    print("="*70)
    print("EVALUATION COMPLETE")
    print("="*70)
    
    return results


if __name__ == "__main__":
    # Run the evaluation
    results = run_needle_code_based_evaluation()
    
    if results:
        print(f"\n✓ Evaluation completed successfully!")
        print(f"  Accuracy: {results['accuracy']*100:.1f}%")
        print(f"  Passed: {results['passed']}/{results['total_queries']}")
        print(f"  Failed: {results['failed']}/{results['total_queries']}")
        print()
        print(f"  Results saved to: graders/needle_agent/code_based/results/needle_code_based_results.json")
    else:
        print(f"\n✗ Evaluation failed to complete")
        sys.exit(1)
