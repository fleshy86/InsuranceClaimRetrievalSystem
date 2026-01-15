"""
Summary Agent - Human Evaluation Helper
========================================
Runs the 5 human evaluation queries and generates Summary Agent responses
for manual review and scoring.

This script:
1. Loads the 5 human evaluation queries
2. Runs each through the Summary Agent
3. Displays the results for manual evaluation
4. Optionally saves responses to a review file

Usage (from project root):
    python graders/summary_agent/human/run_human_evaluation_helper.py

Output:
    - Console display of all 5 responses
    - Optional: summary_human_responses.txt for easy reference
"""

import sys
from pathlib import Path
from dotenv import load_dotenv
import json

# Add project root to path
import os
project_root = Path(os.getcwd())
sys.path.insert(0, str(project_root))

from agents.summary_agent import SummaryAgent


def run_human_evaluation_helper():
    """
    Run human evaluation queries and display Summary Agent responses.
    """
    
    print("="*70)
    print("SUMMARY AGENT - HUMAN EVALUATION HELPER")
    print("="*70)
    print()
    print("This script runs the 5 human evaluation queries")
    print("and displays Summary Agent responses for your manual review.")
    print()
    
    # Load environment
    load_dotenv()
    print("✓ Environment loaded")
    
    # Initialize Summary Agent
    try:
        summary = SummaryAgent(storage_dir="storage/summary_index")
        print("✓ Summary Agent initialized")
    except Exception as e:
        print(f"✗ Failed to initialize Summary Agent: {e}")
        return
    
    # Load queries
    queries_file = Path(__file__).parent / 'summary_human_queries.json'
    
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
        print(f"  Type: {query_data['query_type']}")
        print()
        print(f"  Query: \"{query_data['query']}\"")
        print()
        
        try:
            # Get Summary Agent's answer
            answer = summary.answer(query_data['query'])
            
            print(f"  Summary Agent's Answer:")
            print(f"    {answer}")
            print()
            
            # Store for later
            responses.append({
                'query_id': query_data['id'],
                'query': query_data['query'],
                'answer': answer,
                'difficulty': query_data['difficulty'],
                'query_type': query_data['query_type']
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
    
    print("Next Steps:")
    print("1. Review the responses above")
    print("2. Fill out the evaluation form: summary_human_evaluation_form.md")
    print("3. Score each query using the rubric: summary_human_rubric.md")
    print("4. Record results in: summary_human_results_template.json")
    print()
    
    # Save to file for reference
    save_option = input("Save responses to file for easy reference? (y/n): ").strip().lower()
    
    if save_option == 'y':
        output_file = Path(__file__).parent / 'summary_human_responses.txt'
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("SUMMARY AGENT - HUMAN EVALUATION RESPONSES\n")
            f.write("="*70 + "\n\n")
            
            for i, resp in enumerate(responses, 1):
                f.write(f"[Query {i}/5] {resp['query_id']}\n")
                f.write(f"Difficulty: {resp['difficulty'].upper()}\n")
                f.write(f"Type: {resp['query_type']}\n\n")
                f.write(f"Query: \"{resp['query']}\"\n\n")
                f.write(f"Summary Agent's Answer:\n")
                f.write(f"{resp['answer']}\n\n")
                f.write("-"*70 + "\n\n")
        
        print(f"✓ Responses saved to: {output_file}")
    
    print()
    print("="*70)
    print("HELPER COMPLETE")
    print("="*70)
    print()
    print("Comparison with Model-Based Grader:")
    print("  Pass Rate: 100% (15/15)")
    print("  Average Score: 89.3%")
    print("  Comprehensiveness: 80.7%")
    print("  Accuracy: 96.7%")
    print("  Coherence: 94.0%")
    print("  Conciseness: 86.0%")
    print()
    print("Now it's your turn to evaluate! Use the evaluation form to record your scores.")


if __name__ == "__main__":
    run_human_evaluation_helper()
