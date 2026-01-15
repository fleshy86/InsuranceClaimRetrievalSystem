"""
Manager Agent - Human Evaluation Helper
========================================
Runs the 5 human evaluation queries and generates Manager responses
for manual review and scoring.

This script:
1. Loads the 5 human evaluation queries
2. Runs each through the Manager Agent
3. Displays the results for manual evaluation
4. Optionally saves responses to a review file

Usage (from project root):
    python graders/manager_agent/human/run_human_evaluation_helper.py

Output:
    - Console display of all 5 responses
    - Optional: manager_human_responses.txt for easy reference
"""

import sys
from pathlib import Path
from dotenv import load_dotenv
import json

# Add project root to path
import os
project_root = Path(os.getcwd())
sys.path.insert(0, str(project_root))

from agents.manager_agent import ManagerAgent


def run_human_evaluation_helper():
    """
    Run human evaluation queries and display Manager responses.
    """
    
    print("="*70)
    print("MANAGER AGENT - HUMAN EVALUATION HELPER")
    print("="*70)
    print()
    print("This script runs the 5 human evaluation queries")
    print("and displays Manager Agent responses for your manual review.")
    print()
    
    # Load environment
    load_dotenv()
    print("✓ Environment loaded")
    
    # Initialize Manager
    try:
        manager = ManagerAgent(model="gpt-4o-mini", memory_client=None)
        print("✓ Manager Agent initialized")
    except Exception as e:
        print(f"✗ Failed to initialize Manager: {e}")
        return
    
    # Load queries
    queries_file = Path(__file__).parent / 'manager_human_queries.json'
    
    try:
        with open(queries_file, 'r') as f:
            data = json.load(f)
        queries = data['queries']
        print(f"✓ Loaded {len(queries)} evaluation queries")
    except Exception as e:
        print(f"✗ Failed to load queries: {e}")
        return
    
    print()
    print("="*70)
    print("RUNNING EVALUATION QUERIES")
    print("="*70)
    print()
    
    responses = []
    
    for i, query_data in enumerate(queries, 1):
        print(f"[Query {i}/5] {query_data['id']}")
        print(f"  Difficulty: {query_data['difficulty'].upper()}")
        print(f"  Expected: {query_data['expected_agent']}")
        print()
        print(f"  Query: \"{query_data['query']}\"")
        print()
        
        try:
            # Get Manager's classification (not full routing, just decision)
            classification = manager.classify_query(query_data['query'])
            
            # Map to agent name
            agent_mapping = {
                "memory": "memory_tool",
                "summary": "summary",
                "needle": "needle"
            }
            
            actual_agent = agent_mapping[classification['query_type']]
            
            print(f"  Manager's Decision:")
            print(f"    Routed to: {actual_agent}")
            print(f"    Confidence: {classification['confidence']}")
            print(f"    Reasoning: {classification['reasoning']}")
            print()
            
            # Store for later
            responses.append({
                'query_id': query_data['id'],
                'query': query_data['query'],
                'expected_agent': query_data['expected_agent'],
                'actual_agent': actual_agent,
                'confidence': classification['confidence'],
                'reasoning': classification['reasoning'],
                'difficulty': query_data['difficulty']
            })
            
        except Exception as e:
            print(f"  ✗ Error: {e}")
            print()
            continue
        
        print("-"*70)
        print()
    
    # Summary
    print("="*70)
    print("ALL QUERIES COMPLETED")
    print("="*70)
    print()
    
    # Quick agreement check
    agreements = sum(1 for r in responses if r['actual_agent'] == r['expected_agent'])
    print(f"Quick Check: {agreements}/{len(responses)} match expected routing")
    print()
    
    # Offer to save
    print("Next Steps:")
    print("1. Review the responses above")
    print("2. Fill out the evaluation form: manager_human_evaluation_form.md")
    print("3. Score each query using the rubric: manager_human_rubric.md")
    print("4. Record results in: manager_human_results_template.json")
    print()
    
    # Save to file for reference
    save_option = input("Save responses to file for easy reference? (y/n): ").strip().lower()
    
    if save_option == 'y':
        output_file = Path(__file__).parent / 'manager_human_responses.txt'
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("MANAGER AGENT - HUMAN EVALUATION RESPONSES\n")
            f.write("="*70 + "\n\n")
            
            for i, resp in enumerate(responses, 1):
                f.write(f"[Query {i}/5] {resp['query_id']}\n")
                f.write(f"Difficulty: {resp['difficulty'].upper()}\n")
                f.write(f"Expected: {resp['expected_agent']}\n\n")
                f.write(f"Query: \"{resp['query']}\"\n\n")
                f.write(f"Manager's Decision:\n")
                f.write(f"  Routed to: {resp['actual_agent']}\n")
                f.write(f"  Confidence: {resp['confidence']}\n")
                f.write(f"  Reasoning: {resp['reasoning']}\n\n")
                f.write("-"*70 + "\n\n")
        
        print(f"✓ Responses saved to: {output_file}")
    
    print()
    print("="*70)
    print("HELPER COMPLETE")
    print("="*70)


if __name__ == "__main__":
    run_human_evaluation_helper()
