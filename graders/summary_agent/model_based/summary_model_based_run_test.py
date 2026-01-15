"""
Summary Agent - Model-Based Evaluation Runner
==============================================
Runs all 15 model-based queries through Summary Agent and evaluates with LLM judge.

Usage (from project root):
    python graders/summary_agent/model_based/summary_model_based_run_test.py

This script:
1. Loads the insurance claim PDF (for judge reference)
2. Loads the 15 test queries
3. Runs each query through Summary Agent
4. Evaluates each response with GPT-4o judge
5. Saves results to JSON

Expected cost: ~$0.51 for all 15 queries (see grader.py for detailed breakdown)
"""

import sys
from pathlib import Path
import json
from dotenv import load_dotenv

# Add project root to path
import os
project_root = Path(os.getcwd())
sys.path.insert(0, str(project_root))

from agents.summary_agent import SummaryAgent
from graders.summary_agent.model_based.summary_model_based_grader import SummaryModelBasedGrader


def load_pdf_text(pdf_path: str) -> str:
    """
    Load and extract text from the insurance claim PDF using PyMuPDF.
    
    Args:
        pdf_path: Path to PDF file
        
    Returns:
        Extracted text content
    """
    try:
        import fitz  # PyMuPDF
        
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text() + "\n\n"
        doc.close()
        
        return text
    
    except ImportError:
        raise ImportError(
            "PyMuPDF (fitz) is required for PDF extraction. "
            "Install it with: pip install PyMuPDF"
        )


def run_model_based_evaluation():
    """
    Run model-based evaluation for Summary Agent.
    """
    
    print("="*70)
    print("SUMMARY AGENT - MODEL-BASED EVALUATION")
    print("="*70)
    print()
    
    # Load environment
    load_dotenv()
    print("✓ Environment loaded")
    
    # Paths
    queries_file = Path(__file__).parent / 'summary_model_based_queries.json'
    pdf_path = project_root / 'data' / 'insurance_claim_timeline_enhanced.pdf'
    
    # Alternative PDF paths to try
    pdf_paths_to_try = [
        pdf_path,
        project_root / 'data' / 'insuranceClaimTimeline.pdf',
        project_root / 'insurance_claim_timeline_enhanced.pdf',
        project_root / 'insuranceClaimTimeline.pdf',
    ]
    
    # Find PDF
    pdf_text = None
    for path in pdf_paths_to_try:
        if path.exists():
            print(f"✓ Found PDF at: {path}")
            try:
                pdf_text = load_pdf_text(str(path))
                print(f"✓ Extracted PDF text ({len(pdf_text)} characters)")
                break
            except Exception as e:
                print(f"✗ Failed to extract PDF: {e}")
                continue
    
    if not pdf_text:
        print("\n✗ ERROR: Could not find or extract insurance claim PDF")
        print("Tried paths:")
        for path in pdf_paths_to_try:
            print(f"  - {path}")
        print("\nPlease ensure the PDF is in the correct location.")
        return
    
    # Load queries
    try:
        with open(queries_file, 'r') as f:
            data = json.load(f)
        queries = data['queries']
        print(f"✓ Loaded {len(queries)} test queries")
    except Exception as e:
        print(f"✗ Failed to load queries: {e}")
        return
    
    # Initialize Summary Agent
    try:
        summary_agent = SummaryAgent(storage_dir="storage/summary_index")
        print("✓ Summary Agent initialized")
    except Exception as e:
        print(f"✗ Failed to initialize Summary Agent: {e}")
        return
    
    # Initialize grader with PDF reference
    try:
        grader = SummaryModelBasedGrader(
            judge_model="gpt-4o",
            pass_threshold=0.6,
            reference_document=pdf_text
        )
        print("✓ Model-based grader initialized (with PDF reference)")
    except Exception as e:
        print(f"✗ Failed to initialize grader: {e}")
        return
    
    print()
    print("="*70)
    print("RUNNING EVALUATIONS")
    print("="*70)
    print(f"This will cost approximately $0.51 for all {len(queries)} queries")
    print("(See summary_model_based_grader.py for cost breakdown)")
    print()
    
    # Run queries and collect answers
    queries_with_answers = []
    
    for i, query_data in enumerate(queries, 1):
        print(f"\n[{i}/{len(queries)}] {query_data['id']}")
        print(f"  Query: '{query_data['query']}'")
        
        try:
            # Get Summary Agent's answer
            answer = summary_agent.answer(query_data['query'])
            
            queries_with_answers.append({
                'query_id': query_data['id'],
                'query': query_data['query'],
                'agent_answer': answer,
                'expected_elements': query_data.get('expected_elements', [])
            })
            
            print(f"  ✓ Answer generated ({len(answer)} chars)")
            
        except Exception as e:
            print(f"  ✗ Error getting answer: {e}")
            queries_with_answers.append({
                'query_id': query_data['id'],
                'query': query_data['query'],
                'agent_answer': f"ERROR: {str(e)}",
                'expected_elements': query_data.get('expected_elements', [])
            })
    
    print()
    print("="*70)
    print("EVALUATING WITH LLM JUDGE")
    print("="*70)
    print()
    
    # Evaluate all responses
    evaluation_results = grader.evaluate_batch(queries_with_answers)
    
    # Display results
    print()
    print("="*70)
    print("EVALUATION COMPLETE")
    print("="*70)
    print()
    print(f"✓ Evaluation completed successfully!")
    print(f"  Average Score: {evaluation_results['summary']['average_scores']['overall']:.3f}")
    print(f"  Pass Rate: {evaluation_results['summary']['pass_rate']*100:.1f}%")
    print(f"  Passed: {evaluation_results['summary']['passed']}/{evaluation_results['summary']['total_queries']}")
    print()
    print(f"  Score Breakdown:")
    print(f"    Comprehensiveness: {evaluation_results['summary']['average_scores']['comprehensiveness']:.3f}")
    print(f"    Accuracy: {evaluation_results['summary']['average_scores']['accuracy']:.3f}")
    print(f"    Coherence: {evaluation_results['summary']['average_scores']['coherence']:.3f}")
    print(f"    Conciseness: {evaluation_results['summary']['average_scores']['conciseness']:.3f}")
    print()
    
    # Save results
    results_dir = Path(__file__).parent / 'results'
    results_dir.mkdir(exist_ok=True)
    results_file = results_dir / 'summary_model_based_results.json'
    
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump(evaluation_results, f, indent=2, ensure_ascii=False)
    
    print(f"  Results saved to: {results_file}")
    print()
    
    # Show failed queries (if any)
    failed = [r for r in evaluation_results['results'] if not r['evaluation']['passed']]
    if failed:
        print("="*70)
        print(f"FAILED QUERIES ({len(failed)})")
        print("="*70)
        for result in failed:
            print(f"\n{result['query_id']}: {result['query']}")
            print(f"  Score: {result['evaluation']['overall_score']:.3f}")
            print(f"  Breakdown:")
            for criterion, score in result['evaluation']['scores'].items():
                print(f"    {criterion}: {score:.3f}")
            print(f"  Reasoning: {result['evaluation']['reasoning'][:200]}...")
    
    print()
    print("="*70)
    print("MODEL-BASED EVALUATION COMPLETE")
    print("="*70)


if __name__ == "__main__":
    run_model_based_evaluation()
