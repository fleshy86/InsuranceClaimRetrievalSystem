"""
Main Orchestrator - Insurance Claim Retrieval System
=====================================================
Runs the complete evaluation pipeline:
1. Initializes all agents (Manager, Summary, Needle)
2. Loads MCP tools (Memory)
3. Runs test suite queries
4. Evaluates results with LLM-as-judge
5. Generates comprehensive report

Usage:
------
python main.py                           # Run full evaluation
python main.py --query "..."             # Query the system interactively
python main.py --stats                   # Show system statistics only
python main.py --eval <agent> <type>     # Run agent evaluation
  Examples:
    python main.py --eval manager code_based
    python main.py --eval needle model_based
    python main.py --eval summary model_based

Design:
-------
- Coordinates all system components
- Runs evaluation on test suite
- Generates results for README
- Provides interactive query mode
- Integrates agent-specific evaluations
"""

import os
import sys
import argparse
import json
from datetime import datetime
from typing import Dict, List, Any
from dotenv import load_dotenv

load_dotenv() # Load API key from .env file

# Add project directories to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'agents'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'evaluation'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'mcp'))

from agents.manager_agent import ManagerAgent
from agents.summary_agent import SummaryAgent
from agents.needle_agent import NeedleAgent
from evaluation.evaluator import ClaimEvaluator
from mcp.mcp_tools import MemoryMCPClient
import test_suite

# Import build_indexes functions for checking/building indexes
try:
    from build_indexes import check_index_exists, build_hierarchical_index, build_summary_index
    BUILD_INDEXES_AVAILABLE = True
except ImportError:
    BUILD_INDEXES_AVAILABLE = False


class InsuranceClaimSystem:
    """
    Main orchestrator for the insurance claim retrieval system.
    """
    
    def __init__(self, auto_build_indexes: bool = True, pdf_path: str = "insuranceClaimTimeline.pdf"):
        """
        Initialize the complete system.
        
        Args:
            auto_build_indexes: Automatically build indexes if missing (default: True)
            pdf_path: Path to PDF file for building indexes if needed
        """
        # API key is set at module level (top of file)
        # All agents will inherit it from os.environ
        
        print("="*70)
        print("INSURANCE CLAIM RETRIEVAL SYSTEM")
        print("="*70)
        print("Initializing system components...")
        print()
        
        # Check and build indexes if needed
        self._check_and_build_indexes(auto_build_indexes, pdf_path)
        
        # Initialize agents
        self.summary_agent = None
        self.needle_agent = None
        self.memory_client = None
        self.manager_agent = None
        self.evaluator = None
        
        self._initialize_agents()
        self._initialize_evaluator()
        
        print()
        print("="*70)
        print("✓ SYSTEM READY")
        print("="*70)
        print()
    
    def _check_and_build_indexes(self, auto_build: bool, pdf_path: str):
        """
        Check if indexes exist and build them if needed.
        
        Args:
            auto_build: Whether to automatically build missing indexes
            pdf_path: Path to PDF file for building
        """
        hierarchical_dir = "storage/hierarchical_index"
        summary_dir = "storage/summary_index"
        
        # Check if indexes exist
        hierarchical_exists = BUILD_INDEXES_AVAILABLE and check_index_exists(hierarchical_dir)
        summary_exists = BUILD_INDEXES_AVAILABLE and check_index_exists(summary_dir)
        
        if hierarchical_exists and summary_exists:
            print("✓ Indexes found:")
            print(f"  • Hierarchical index: {hierarchical_dir}")
            print(f"  • Summary index: {summary_dir}")
            print()
            return
        
        # Some indexes missing
        missing = []
        if not hierarchical_exists:
            missing.append("hierarchical")
        if not summary_exists:
            missing.append("summary")
        
        print(f"⚠️  Missing indexes: {', '.join(missing)}")
        print()
        
        if not auto_build:
            print("Auto-build disabled. Please run: python build_indexes.py")
            raise RuntimeError(f"Missing indexes: {', '.join(missing)}")
        
        if not BUILD_INDEXES_AVAILABLE:
            print("✗ build_indexes module not available")
            print("Please run: python build_indexes.py")
            raise RuntimeError("Cannot auto-build indexes: build_indexes module not found")
        
        if not os.path.exists(pdf_path):
            print(f"✗ PDF file not found: {pdf_path}")
            print("Please provide correct PDF path or run build_indexes.py manually")
            raise RuntimeError(f"PDF file not found: {pdf_path}")
        
        print(f"Building missing indexes from: {pdf_path}")
        print()
        
        # Build missing indexes
        try:
            if not hierarchical_exists:
                print("Building hierarchical index...")
                build_hierarchical_index(pdf_path, force_rebuild=False)
                print()
            
            if not summary_exists:
                print("Building summary index...")
                build_summary_index(pdf_path, force_rebuild=False)
                print()
            
            print("✓ All indexes built successfully!")
            print()
            
        except Exception as e:
            print(f"✗ Failed to build indexes: {e}")
            print("Please run build_indexes.py manually to investigate the issue")
            raise
    
    def _initialize_agents(self):
        """
        Initialize all agents and MCP tools.
        """
        print("Initializing agents...")
        
        # Initialize Summary Agent
        try:
            self.summary_agent = SummaryAgent(
                storage_dir="storage/summary_index"
            )
        except Exception as e:
            print(f"  ⚠️  Summary agent initialization failed: {e}")
            self.summary_agent = None
        
        # Initialize Needle Agent
        try:
            self.needle_agent = NeedleAgent(
                storage_dir="storage/hierarchical_index",
                similarity_top_k=6
            )
        except Exception as e:
            print(f"  ⚠️  Needle agent initialization failed: {e}")
            self.needle_agent = None
        
        # Initialize MCP Memory Client
        try:
            self.memory_client = MemoryMCPClient()
            print("  ✓ Memory MCP client initialized")
        except Exception as e:
            print(f"  ⚠️  MCP client initialization failed: {e}")
            self.memory_client = None
        
        # Initialize Manager Agent (router)
        try:
            self.manager_agent = ManagerAgent(
                model="gpt-4o-mini",
                memory_client=self.memory_client
            )
        except Exception as e:
            print(f"  ✗ Manager agent initialization FAILED: {e}")
            raise
    
    def _initialize_evaluator(self):
        """
        Initialize the LLM-as-judge evaluator.
        """
        print("\nInitializing evaluator...")
        
        try:
            self.evaluator = ClaimEvaluator(judge_model="gpt-4o")
        except Exception as e:
            print(f"  ⚠️  Evaluator initialization failed: {e}")
            self.evaluator = None
    
    def query(self, user_query: str, verbose: bool = True) -> Dict[str, Any]:
        """
        Query the system (routes to appropriate agent).
        
        Args:
            user_query: User's question
            verbose: Whether to print detailed output
            
        Returns:
            Result dictionary with answer and metadata
        """
        if not verbose:
            # Temporarily suppress print statements
            import io
            import contextlib
            
            f = io.StringIO()
            with contextlib.redirect_stdout(f):
                return self.manager_agent.route_query(
                    user_query,
                    needle_agent=self.needle_agent,
                    summary_agent=self.summary_agent
                )
        else:
            return self.manager_agent.route_query(
                user_query,
                needle_agent=self.needle_agent,
                summary_agent=self.summary_agent
            )
    
    def run_evaluation(self, save_results: bool = True) -> Dict[str, Any]:
        """
        Run comprehensive evaluation using test suite and LLM-as-judge.
        
        Args:
            save_results: Whether to save results to JSON file
            
        Returns:
            Evaluation results dictionary
        """
        print("\n" + "="*70)
        print("EVALUATION MODE")
        print("="*70)
        print(f"Test Suite: {len(test_suite.TEST_QUERIES)} queries")
        print()
        
        if not self.evaluator:
            print("✗ Evaluator not available. Cannot run evaluation.")
            return None
        
        # Run evaluation on test suite
        results = {
            "individual_results": [],
            "summary": None
        }
        
        print("Running queries through system...")
        print()
        
        for i, test_query in enumerate(test_suite.TEST_QUERIES, 1):
            print(f"[{i}/{len(test_suite.TEST_QUERIES)}] {test_query.query_type.upper()}: {test_query.query[:60]}...")
            
            try:
                # Get system answer
                system_result = self.query(test_query.query, verbose=False)
                
                # Evaluate with LLM judge
                eval_result = self.evaluator.evaluate_response(
                    query=test_query.query,
                    system_answer=system_result['answer'],
                    ground_truth=test_query.expected_answer,
                    query_metadata={
                        'query_type': test_query.query_type,
                        'difficulty': test_query.difficulty,
                        'category': test_query.category
                    }
                )
                
                # Combine results
                result = {
                    "query": test_query.query,
                    "query_type": test_query.query_type,
                    "difficulty": test_query.difficulty,
                    "agent_used": system_result['agent_used'],
                    "system_answer": system_result['answer'],
                    "ground_truth": test_query.expected_answer,
                    "overall_score": eval_result['overall_score'],
                    "passed": eval_result['passed'],
                    "metrics": eval_result['metrics']
                }
                
                results["individual_results"].append(result)
                
                status = "✓" if result['passed'] else "✗"
                print(f"  {status} Score: {result['overall_score']:.3f}")
                
            except Exception as e:
                print(f"  ✗ Error: {e}")
                # Add failed result
                results["individual_results"].append({
                    "query": test_query.query,
                    "query_type": test_query.query_type,
                    "difficulty": test_query.difficulty,
                    "agent_used": None,
                    "system_answer": None,
                    "ground_truth": test_query.expected_answer,
                    "overall_score": 0.0,
                    "passed": False,
                    "metrics": {
                        "answer_correctness": {"score": 0.0, "explanation": f"Error: {e}"},
                        "context_relevancy": {"score": 0.0, "explanation": "N/A"},
                        "context_recall": {"score": 0.0, "explanation": "N/A"}
                    }
                })
        
        print()
        
        # Calculate summary statistics
        results["summary"] = self.evaluator.calculate_summary(results["individual_results"])
        
        print("="*70)
        print("EVALUATION COMPLETE")
        print("="*70)
        self.evaluator.print_summary(results["summary"])
        
        # Save results if requested
        if save_results:
            self._save_results(results)
        
        return results
    
    def _save_results(self, results: Dict[str, Any]):
        """
        Save evaluation results to JSON file.
        
        Args:
            results: Evaluation results dictionary
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"evaluation_results_{timestamp}.json"
        
        # Create evaluation directory if needed
        os.makedirs("evaluation/results", exist_ok=True)
        filepath = os.path.join("evaluation/results", filename)
        
        # Prepare results for JSON (convert non-serializable objects)
        serializable_results = {
            "timestamp": timestamp,
            "summary": results["summary"],
            "individual_results": []
        }
        
        for result in results["individual_results"]:
            serializable_result = {
                "query": result["query"],
                "query_type": result["query_type"],
                "difficulty": result.get("difficulty", "unknown"),
                "agent_used": result["agent_used"],
                "system_answer": result["system_answer"],
                "ground_truth": result["ground_truth"],
                "overall_score": result["overall_score"],
                "passed": result["passed"],
                "metrics": {
                    "answer_correctness": {
                        "score": result["metrics"]["answer_correctness"]["score"],
                        "explanation": result["metrics"]["answer_correctness"]["explanation"]
                    },
                    "context_relevancy": {
                        "score": result["metrics"]["context_relevancy"]["score"],
                        "explanation": result["metrics"]["context_relevancy"]["explanation"]
                    },
                    "context_recall": {
                        "score": result["metrics"]["context_recall"]["score"],
                        "explanation": result["metrics"]["context_recall"]["explanation"]
                    }
                }
            }
            serializable_results["individual_results"].append(serializable_result)
        
        # Save to file
        with open(filepath, 'w') as f:
            json.dump(serializable_results, f, indent=2)
        
        print(f"\n✓ Results saved to: {filepath}")
    
    def interactive_mode(self):
        """
        Run system in interactive query mode.
        """
        print("\n" + "="*70)
        print("INTERACTIVE MODE")
        print("="*70)
        print("Enter queries to test the system. Type 'quit' to exit.")
        print("Commands:")
        print("  'stats' - Show test suite statistics")
        print("  'quit'  - Exit interactive mode")
        print("="*70)
        print()
        
        while True:
            try:
                user_input = input("\nQuery: ").strip()
                
                if user_input.lower() == 'quit':
                    print("\nExiting interactive mode.")
                    break
                
                if user_input.lower() == 'stats':
                    test_suite.print_test_summary()
                    continue
                
                if not user_input:
                    continue
                
                # Query the system
                result = self.query(user_input, verbose=True)
                
                print("\n" + "="*70)
                print("RESULT")
                print("="*70)
                print(f"Agent used: {result['agent_used']}")
                print(f"Query type: {result['query_type']}")
                print(f"\nAnswer:\n{result['answer']}")
                print("="*70)
                
            except KeyboardInterrupt:
                print("\n\nExiting interactive mode.")
                break
            except Exception as e:
                print(f"\n✗ Error: {e}")
    
    def print_statistics(self):
        """
        Print system statistics and test suite info.
        """
        print("\n" + "="*70)
        print("SYSTEM STATISTICS")
        print("="*70)
        
        print("\nComponents:")
        print(f"  Summary Agent:  {'✓ Ready' if self.summary_agent else '✗ Not available'}")
        print(f"  Needle Agent:   {'✓ Ready' if self.needle_agent else '✗ Not available'}")
        print(f"  Manager Agent:  {'✓ Ready' if self.manager_agent else '✗ Not available'}")
        print(f"  Memory MCP:     {'✓ Ready' if self.memory_client else '✗ Not available'}")
        print(f"  Evaluator:      {'✓ Ready' if self.evaluator else '✗ Not available'}")
        
        print("\n" + "-"*70)
        test_suite.print_test_summary()
        print("="*70)


def run_agent_evaluation(agent_name: str, eval_type: str):
    """
    Run evaluation for a specific agent and evaluation type.
    
    Args:
        agent_name: 'manager', 'needle', or 'summary'
        eval_type: 'code_based', 'model_based', or 'human'
        
    Returns:
        0 on success, 1 on failure
    """
    # Validate inputs
    valid_agents = ['manager', 'needle', 'summary']
    valid_eval_types = ['code_based', 'model_based', 'human']
    
    if agent_name not in valid_agents:
        print(f"✗ Invalid agent: {agent_name}")
        print(f"  Valid options: {', '.join(valid_agents)}")
        return 1
    
    if eval_type not in valid_eval_types:
        print(f"✗ Invalid evaluation type: {eval_type}")
        print(f"  Valid options: {', '.join(valid_eval_types)}")
        return 1
    
    # Check if human evaluation (not executable, provide instructions)
    if eval_type == 'human':
        print("="*70)
        print(f"{agent_name.upper()} AGENT - HUMAN EVALUATION")
        print("="*70)
        print()
        print("Human evaluation is a manual process.")
        print("To run human evaluation:")
        print()
        print(f"  python graders/{agent_name}_agent/human/run_human_evaluation_helper.py")
        print()
        print("This will:")
        print("  1. Run the 5 human evaluation queries")
        print("  2. Display agent responses")
        print("  3. Save responses for your manual review")
        print()
        print("Then:")
        print(f"  1. Review: graders/{agent_name}_agent/human/{agent_name}_human_rubric.md")
        print(f"  2. Score:  graders/{agent_name}_agent/human/{agent_name}_human_evaluation_form.md")
        print(f"  3. Record: graders/{agent_name}_agent/human/{agent_name}_human_results_template.json")
        print()
        print("="*70)
        return 0
    
    # Construct path to test runner
    test_runner_path = f"graders/{agent_name}_agent/{eval_type}/{agent_name}_{eval_type}_run_test.py"
    
    # Check if test runner exists
    if not os.path.exists(test_runner_path):
        print(f"✗ Test runner not found: {test_runner_path}")
        print(f"\nExpected location:")
        print(f"  graders/{agent_name}_agent/{eval_type}/")
        return 1
    
    print("="*70)
    print(f"{agent_name.upper()} AGENT - {eval_type.upper().replace('_', '-')} EVALUATION")
    print("="*70)
    print(f"Running: {test_runner_path}")
    print()
    
    # Import and run the test
    try:
        # Add grader directory to path
        grader_dir = os.path.join('graders', f'{agent_name}_agent', eval_type)
        sys.path.insert(0, grader_dir)
        
        # Import the run function
        if agent_name == 'manager' and eval_type == 'code_based':
            from manager_code_based_run_test import run_manager_code_based_evaluation
            results = run_manager_code_based_evaluation()
        elif agent_name == 'manager' and eval_type == 'model_based':
            from manager_model_based_run_test import run_manager_model_based_evaluation
            results = run_manager_model_based_evaluation()
        elif agent_name == 'needle' and eval_type == 'code_based':
            from needle_code_based_run_test import run_needle_code_based_evaluation
            results = run_needle_code_based_evaluation()
        elif agent_name == 'needle' and eval_type == 'model_based':
            from needle_model_based_run_test import run_needle_model_based_evaluation
            results = run_needle_model_based_evaluation()
        elif agent_name == 'summary' and eval_type == 'model_based':
            from summary_model_based_run_test import run_summary_model_based_evaluation
            results = run_summary_model_based_evaluation()
        elif agent_name == 'summary' and eval_type == 'code_based':
            print("✗ Summary Agent does not have code-based evaluation")
            print("  (Code-based evaluation requires exact matching, which doesn't apply to summaries)")
            print()
            print("Available evaluation types for Summary Agent:")
            print("  - model_based: python main.py --eval summary model_based")
            print("  - human:       python main.py --eval summary human")
            return 1
        else:
            print(f"✗ Evaluation not implemented: {agent_name} {eval_type}")
            return 1
        
        if results:
            print()
            print("="*70)
            print("✓ EVALUATION COMPLETED SUCCESSFULLY")
            print("="*70)
            return 0
        else:
            print()
            print("="*70)
            print("✗ EVALUATION FAILED")
            print("="*70)
            return 1
            
    except ImportError as e:
        print(f"✗ Failed to import test runner: {e}")
        print(f"\nMake sure the following files exist:")
        print(f"  - {test_runner_path}")
        print(f"  - graders/{agent_name}_agent/{eval_type}/{agent_name}_{eval_type}_grader.py")
        print(f"  - graders/{agent_name}_agent/{eval_type}/{agent_name}_{eval_type}_queries.json")
        return 1
    except Exception as e:
        print(f"✗ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


def main():
    """
    Main entry point with command-line argument handling.
    """
    parser = argparse.ArgumentParser(
        description="Insurance Claim Retrieval System - Evaluation & Query Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                                    # Run full system evaluation
  python main.py --query "What was the claim cost?" # Single query
  python main.py --interactive                      # Interactive mode
  python main.py --stats                            # Show statistics
  python main.py --eval manager code_based          # Run Manager code-based evaluation
  python main.py --eval needle model_based          # Run Needle model-based evaluation
  python main.py --eval summary model_based         # Run Summary model-based evaluation
        """
    )
    parser.add_argument(
        "--query",
        type=str,
        help="Query the system with a specific question"
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Run in interactive query mode"
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show system statistics only"
    )
    parser.add_argument(
        "--eval",
        nargs=2,
        metavar=("<agent>", "<type>"),
        help="Run agent evaluation: <agent> = manager|needle|summary, <type> = code_based|model_based|human"
    )
    parser.add_argument(
        "--no-eval",
        action="store_true",
        help="Skip evaluation (only initialize system)"
    )
    parser.add_argument(
        "--no-auto-build",
        action="store_true",
        help="Disable automatic index building (fail if indexes missing)"
    )
    parser.add_argument(
        "--pdf",
        type=str,
        default="insuranceClaimTimeline.pdf",
        help="Path to PDF file for building indexes (default: insuranceClaimTimeline.pdf)"
    )
    
    args = parser.parse_args()
    
    # Handle --eval mode (doesn't require full system initialization)
    if args.eval:
        agent_name, eval_type = args.eval
        return run_agent_evaluation(agent_name, eval_type)
    
    # Initialize system for other modes
    try:
        system = InsuranceClaimSystem(
            auto_build_indexes=not args.no_auto_build,
            pdf_path=args.pdf
        )
    except Exception as e:
        print(f"\n✗ System initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Handle different modes
    if args.stats:
        # Just show statistics
        system.print_statistics()
        return 0
    
    if args.query:
        # Single query mode
        result = system.query(args.query, verbose=True)
        print("\n" + "="*70)
        print("RESULT")
        print("="*70)
        print(f"Agent used: {result['agent_used']}")
        print(f"Query type: {result['query_type']}")
        print(f"\nAnswer:\n{result['answer']}")
        print("="*70)
        return 0
    
    if args.interactive:
        # Interactive mode
        system.interactive_mode()
        return 0
    
    # Default mode: Run full evaluation
    if not args.no_eval:
        try:
            results = system.run_evaluation(save_results=True)
            
            # Print key results
            summary = results["summary"]
            print("\n" + "="*70)
            print("KEY RESULTS")
            print("="*70)
            print(f"Overall Pass Rate:    {summary['pass_rate']:.1f}%")
            print(f"Average Score:        {summary['average_scores']['overall']:.3f}")
            print(f"Answer Correctness:   {summary['average_scores']['answer_correctness']:.3f}")
            print(f"Context Relevancy:    {summary['average_scores']['context_relevancy']:.3f}")
            print(f"Context Recall:       {summary['average_scores']['context_recall']:.3f}")
            print("="*70)
            
            return 0
            
        except Exception as e:
            print(f"\n✗ Evaluation failed: {e}")
            import traceback
            traceback.print_exc()
            return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
