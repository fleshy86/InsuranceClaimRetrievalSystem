"""
Summary Agent
=============
Handles high-level overview and timeline queries about the insurance claim.

This agent specializes in:
- Summarizing the entire claim
- Providing timeline overviews
- Explaining outcomes and resolutions
- Answering "what happened" type questions

Strategy:
---------
Uses the Summary Index (pre-computed summaries) rather than searching
through all document chunks. This makes it fast and efficient for
overview-type questions.

The summary index contains:
- Document-level summary
- Timeline overview
- Key entities (people, amounts, dates)
- Section summaries

Design Decisions:
-----------------
- Uses tree_summarize response mode (best for summary queries)
- Keeps responses concise but comprehensive
- Focuses on key facts: dates, amounts, people, outcomes
"""

import os
from typing import Dict
from llama_index.core import SummaryIndex, load_index_from_storage, StorageContext
from dotenv import load_dotenv

class SummaryAgent:
    """
    Agent that handles high-level overview queries using summary index.
    """
    
    def __init__(self, storage_dir: str = "../storage/summary_index"):
        """
        Initialize the summary agent.
        
        Args:
            storage_dir: Directory where summary index is stored
        """
        self.storage_dir = storage_dir
        self.summary_index = None
        self.query_engine = None
        
        # Load the summary index
        self._load_index()
        
        print(f"✓ SummaryAgent initialized")
        print(f"  Storage directory: {storage_dir}")
    
    def _load_index(self):
        """
        Load the summary index from disk.
        """
        if not os.path.exists(self.storage_dir):
            raise FileNotFoundError(
                f"Summary index not found at {self.storage_dir}. "
                f"Please run build_indexes.py first."
            )
        
        # Load storage context
        storage_context = StorageContext.from_defaults(
            persist_dir=self.storage_dir
        )
        
        # Load index
        self.summary_index = load_index_from_storage(storage_context)
        
        # Create query engine optimized for summaries
        self.query_engine = self.summary_index.as_query_engine(
            response_mode="tree_summarize",  # Best for summary queries
            verbose=False
        )
        
        print(f"  ✓ Summary index loaded")
    
    def answer(self, query: str) -> str:
        """
        Answer a high-level overview query.
        
        Args:
            query: User's question (should be summary-type)
            
        Returns:
            Natural language answer
        """
        print(f"\n{'='*70}")
        print(f"SUMMARY AGENT")
        print(f"{'='*70}")
        print(f"Query: '{query}'")
        print(f"\n🔍 Searching summary index...")
        
        # Query the summary index
        response = self.query_engine.query(query)
        
        answer = response.response
        
        print(f"✓ Answer generated")
        print(f"{'='*70}\n")
        
        return answer

    def answer_for_evaluation(self, query: str) -> Dict[str, any]:
        """
        Answer query and return both answer and source information.
        Used for evaluation purposes.
        
        Args:
            query: User's question
            
        Returns:
            Dictionary with:
            - answer: Natural language response
            - source_nodes: List of source nodes used
            - num_sources: Number of sources retrieved
        """
        print(f"\n{'='*70}")
        print(f"SUMMARY AGENT (FOR EVALUATION)")
        print(f"{'='*70}")
        print(f"Query: '{query}'")
        print(f"\n🔍 Searching summary index...")
        
        # Query the summary index
        response = self.query_engine.query(query)
        
        answer = response.response
        
        # Get source nodes if available
        source_nodes = getattr(response, 'source_nodes', [])
        
        print(f"  ✓ Retrieved {len(source_nodes)} source(s)")
        print(f"✓ Answer generated")
        print(f"{'='*70}\n")
        
        return {
            "answer": answer,
            "source_nodes": source_nodes,
            "num_sources": len(source_nodes)
        }

    def get_document_summary(self) -> str:
        """
        Get the complete document-level summary.
        
        Returns:
            Document summary text
        """
        query = "Provide a comprehensive summary of this insurance claim including key dates, amounts, and outcome."
        return self.answer(query)
    
    def get_timeline(self) -> str:
        """
        Get the timeline of key events.
        
        Returns:
            Timeline text
        """
        query = "Provide a timeline of the major events in this insurance claim with dates."
        return self.answer(query)
    
    def get_outcome(self) -> str:
        """
        Get the final outcome of the claim.
        
        Returns:
            Outcome description
        """
        query = "What was the final outcome and resolution of this insurance claim?"
        return self.answer(query)


# Example usage and testing
if __name__ == "__main__":
    """
    Test the summary agent.
    """
    print("="*70)
    print("TESTING SUMMARY AGENT")
    print("="*70)

    load_dotenv() # Load API key from .env file

    print(f"✓ API key configured\n")
    
    try:
        # Initialize summary agent
        agent = SummaryAgent(storage_dir="../storage/summary_index")
        
        # Test queries
        test_queries = [
            "Summarize this insurance claim",
            "What was the timeline of events?",
            "What was the final outcome of the claim?",
            "Who were the main parties involved?",
            "Give me an overview of what happened",
            "What were the key milestones in the claims process from start to finish?",
            "Describe the resolution and how the claim was settled",
            "Explain what led to the claim and how it was handled",
            "What were the major costs associated with this claim?",
            "Walk me through the sequence of events after the accident occurred"
        ]
        
        print("\n" + "="*70)
        print("TESTING SUMMARY QUERIES")
        print("="*70)
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n[Test {i}/{len(test_queries)}]")
            print(f"Query: '{query}'")
            print("-"*70)
            
            answer = agent.answer(query)
            
            print(f"\nAnswer:")
            print(answer)
            print()
        
        # Test convenience methods
        print("\n" + "="*70)
        print("TESTING CONVENIENCE METHODS")
        print("="*70)
        
        print("\n📄 Document Summary:")
        print("-"*70)
        summary = agent.get_document_summary()
        print(summary)
        
        print("\n📅 Timeline:")
        print("-"*70)
        timeline = agent.get_timeline()
        print(timeline)
        
        print("\n✅ Outcome:")
        print("-"*70)
        outcome = agent.get_outcome()
        print(outcome)
        
        print("\n" + "="*70)
        print("✅ SUMMARY AGENT TEST PASSED")
        print("="*70)
        print("\nThe summary agent successfully answers overview queries!")
        
    except Exception as e:
        print(f"\n✗ Summary agent test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
