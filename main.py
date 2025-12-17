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
python main.py                    # Run full evaluation
python main.py --query "..."      # Query the system interactively
python main.py --stats            # Show system statistics only

Design:
-------
- Coordinates all system components
- Runs evaluation on test suite
- Generates results for README
- Provides interactive query mode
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
    
    def __init__(self, auto_build_indexes: bool = True, pdf_path: str = "insurance_claim_timeline.pdf"):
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
                result = self.manager_agent.route_query(
                    user_query,
                    summary_agent=self.summary_agent,
                    needle_agent=self.needle_agent
                )
        else:
            result = self.manager_agent.route_query(
                user_query,
                summary_agent=self.summary_agent,
                needle_agent=self.needle_agent
            )
        
        return result
    
    def query_with_retrieval_info(self, user_query: str, query_type: str) -> Dict[str, Any]:
        """
        Query the system and get retrieval information for evaluation.
        
        Args:
            user_query: User's question
            query_type: Expected query type (needle/summary/memory)
            
        Returns:
            Result with answer and retrieval info
        """
        # First route the query
        result = self.query(user_query, verbose=False)
        
        # Get retrieval info based on agent used
        retrieval_info = None
        
        if result["agent_used"] == "NeedleAgent" and self.needle_agent:
            try:
                eval_result = self.needle_agent.answer_for_evaluation(user_query)
                retrieval_info = {
                    "sources": eval_result.get("sources", []),
                    "num_sources": eval_result.get("num_sources", 0)
                }
            except Exception as e:
                print(f"  ⚠️  Could not get needle retrieval info: {e}")
        
        elif result["agent_used"] == "SummaryAgent" and self.summary_agent:
            try:
                eval_result = self.summary_agent.answer_for_evaluation(user_query)
                retrieval_info = {
                    "source_nodes": eval_result.get("source_nodes", []),
                    "num_sources": eval_result.get("num_sources", 0)
                }
            except Exception as e:
                print(f"  ⚠️  Could not get summary retrieval info: {e}")
        
        result["retrieval_info"] = retrieval_info
        return result
    
    def run_evaluation(
        self, 
        test_cases: List[Dict] = None,
        save_results: bool = True
    ) -> Dict[str, Any]:
        """
        Run complete evaluation on test suite.
        
        Args:
            test_cases: List of test cases (uses test_suite.ALL_TEST_CASES if None)
            save_results: Whether to save results to file
            
        Returns:
            Evaluation results dictionary
        """
        if not self.evaluator:
            raise RuntimeError("Evaluator not initialized")
        
        if test_cases is None:
            test_cases = test_suite.ALL_TEST_CASES
        
        print("\n" + "="*70)
        print("RUNNING EVALUATION")
        print("="*70)
        print(f"Test cases: {len(test_cases)}")
        print(f"Judge model: {self.evaluator.judge_model}")
        print("="*70)
        print()
        
        # Run evaluation
        results = self.evaluator.evaluate_test_suite(
            test_cases=test_cases,
            system_query_fn=lambda q: self.query_with_retrieval_info(
                q, 
                [tc for tc in test_cases if tc["query"] == q][0]["query_type"]
            ),
            verbose=True
        )
        
        # Print summary
        print("\n" + "="*70)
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


def main():
    """
    Main entry point with command-line argument handling.
    """
    parser = argparse.ArgumentParser(
        description="Insurance Claim Retrieval System - Evaluation & Query Tool"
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
        default="insurance_claim_timeline.pdf",
        help="Path to PDF file for building indexes (default: insurance_claim_timeline.pdf)"
    )
    
    args = parser.parse_args()
    
    # Initialize system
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
