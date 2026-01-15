"""
Test Runner for Manager Agent Code-Based Evaluation
====================================================
Runs code-based evaluation using the actual Manager Agent.

IMPORTANT: This test runner evaluates ONLY the Manager Agent's routing decisions.
It does NOT require Needle or Summary agents to be functional - they can be None.

Usage:
    python run_manager_code_based_test.py

Requirements:
    - manager_agent.py in the same directory (or adjust path)
    - manager_code_based_queries.json
    - manager_code_based_grader.py
    - OpenAI API key in .env file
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
from manager_code_based_grader import ManagerCodeBasedGrader


def run_manager_code_based_evaluation():
    """
    Run code-based evaluation for Manager Agent.
    
    This test ONLY evaluates routing decisions (which agent the Manager selects).
    We don't need actual Needle/Summary agents - we just check if Manager
    routes correctly based on query type.
    """
    
    print("="*70)
    print("MANAGER AGENT - CODE-BASED EVALUATION")
    print("="*70)
    print()
    
    # Load environment variables (API key)
    load_dotenv()
    print("✓ Environment loaded")
    
    # Initialize Manager Agent
    # Note: We pass memory_client=None since we're only testing routing decisions
    # The manager will still classify queries correctly even without actual agents
    try:
        manager = ManagerAgent(model="gpt-4o-mini", memory_client=None)
        print("✓ Manager Agent initialized")
    except Exception as e:
        print(f"✗ Failed to initialize Manager Agent: {e}")
        return None
    
    print()
    
    # Create wrapper function that matches grader's expected interface
    def get_manager_routing_decision(query: str) -> dict:
        """
        Wrapper that gets Manager's routing decision.
        
        Since we're only testing routing (not full execution), we call
        classify_query() to get the routing decision.
        
        Args:
            query: User query
            
        Returns:
            Dictionary with routing information matching route_query format
        """
        # Get classification (routing decision)
        classification = manager.classify_query(query)
        
        # Map query_type to agent_used for grader compatibility
        agent_mapping = {
            "memory": "memory_tool",
            "summary": "summary",
            "needle": "needle"
        }
        
        # Return in format expected by grader
        return {
            'query': query,
            'query_type': classification['query_type'],
            'agent_used': agent_mapping[classification['query_type']],
            'answer': f"Routed to {classification['query_type']} (evaluation mode - no execution)",
            'reasoning': classification['reasoning']
        }
    
    # Initialize grader
    queries_file = 'manager_code_based_queries.json'
    
    
    # DEBUG
    from pathlib import Path
    test_path = Path(__file__).parent / queries_file
    print(f"DEBUG: Looking for queries at: {test_path}")
    print(f"DEBUG: File exists? {test_path.exists()}")
    print(f"DEBUG: Files in directory: {list(Path(__file__).parent.iterdir())}")
    
    
    
    try:
        grader = ManagerCodeBasedGrader(queries_file)
        print(f"✓ Loaded {len(grader.queries)} test queries from {queries_file}")
        print()
    except FileNotFoundError:
        print(f"✗ Could not find {queries_file}")
        print("  Make sure the file is in the same directory as this script.")
        return None
    
    # Run evaluation
    print("Starting evaluation...")
    print()
    results = grader.run_evaluation(get_manager_routing_decision)
    
    # Save results
    output_file = 'results/manager_code_based_results.json'
    
    # Save results
    results_dir = project_root / 'graders' / 'manager_agent' / 'code_based' / 'results'
    results_dir.mkdir(parents=True, exist_ok=True)
    output_file = results_dir / 'manager_model_based_results.json' 

    grader.save_results(output_file)
    
    print()
    print("="*70)
    print("EVALUATION COMPLETE")
    print("="*70)
    
    return results


if __name__ == "__main__":
    # Run the evaluation
    results = run_manager_code_based_evaluation()
    
    if results:
        # Print final summary
        print(f"\n✓ Evaluation completed successfully!")
        print(f"  Accuracy: {results['accuracy']*100:.1f}%")
        print(f"  Passed: {results['passed']}/{results['total_queries']}")
        print(f"  Failed: {results['failed']}/{results['total_queries']}")
        print()
        print(f"  Detailed results saved to: results/manager_code_based_results.json")
    else:
        print(f"\n✗ Evaluation failed to complete")
        sys.exit(1)
