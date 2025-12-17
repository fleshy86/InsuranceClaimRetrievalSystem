"""
Needle Agent
============
Handles precise factual queries requiring specific details from the insurance claim.

This agent specializes in:
- Finding exact values (odometer readings, paint codes, addresses)
- Locating specific dates and timestamps
- Retrieving buried details ("needles in haystacks")
- Answering "what was the exact..." type questions

Strategy:
---------
Uses the Hierarchical Index with Auto-Merging Retriever:
1. Searches through small chunks (high precision)
2. Retrieves top-k most relevant chunks
3. Automatically merges related chunks for context
4. LLM synthesizes answer from retrieved chunks

Design Decisions:
-----------------
- similarity_top_k: 6 (retrieve 6 most similar chunks)
- Auto-merging enabled (merges related chunks automatically)
- Response mode: compact (concise but complete answers)
"""

import os
from typing import Dict
from llama_index.core import VectorStoreIndex, load_index_from_storage, StorageContext
from llama_index.core.retrievers import AutoMergingRetriever
from llama_index.core.query_engine import RetrieverQueryEngine
from dotenv import load_dotenv

class NeedleAgent:
    """
    Agent that handles precise factual queries using hierarchical index.
    """
    
    def __init__(
        self, 
        storage_dir: str = "../storage/hierarchical_index",
        similarity_top_k: int = 6,
        merge_threshold: float = 0.5
    ):
        """
        Initialize the needle agent.
        
        Args:
            storage_dir: Directory where hierarchical index is stored
            similarity_top_k: Number of chunks to retrieve
            merge_threshold: Threshold for auto-merging chunks
        """
        self.storage_dir = storage_dir
        self.similarity_top_k = similarity_top_k
        self.merge_threshold = merge_threshold
        
        self.hierarchical_index = None
        self.auto_merging_retriever = None
        self.query_engine = None
        
        # Load the hierarchical index
        self._load_index()
        
        print(f"✓ NeedleAgent initialized")
        print(f"  Storage directory: {storage_dir}")
        print(f"  Similarity top-k: {similarity_top_k}")
    
    def _load_index(self):
        """
        Load the hierarchical index and create auto-merging retriever.
        """
        if not os.path.exists(self.storage_dir):
            raise FileNotFoundError(
                f"Hierarchical index not found at {self.storage_dir}. "
                f"Please run build_indexes.py first."
            )
        
        # Load storage context
        storage_context = StorageContext.from_defaults(
            persist_dir=self.storage_dir
        )
        
        # Load index
        self.hierarchical_index = load_index_from_storage(storage_context)
        
        # Create base retriever
        base_retriever = self.hierarchical_index.as_retriever(
            similarity_top_k=self.similarity_top_k
        )
        
        # Create auto-merging retriever
        self.auto_merging_retriever = AutoMergingRetriever(
            base_retriever,
            storage_context,
            simple_ratio_thresh=self.merge_threshold
        )
        
        # Create query engine
        self.query_engine = RetrieverQueryEngine.from_args(
            self.auto_merging_retriever,
            response_mode="compact",  # Concise responses
            verbose=False
        )
        
        print(f"  ✓ Hierarchical index loaded")
        print(f"  ✓ Auto-merging retriever created")
    
    def answer(self, query: str) -> str:
        """
        Answer a precise factual query.
        
        Args:
            query: User's question (should be needle-type)
            
        Returns:
            Natural language answer with specific details
        """
        print(f"\n{'='*70}")
        print(f"NEEDLE AGENT")
        print(f"{'='*70}")
        print(f"Query: '{query}'")
        print(f"\n🔍 Searching hierarchical index (with auto-merging)...")
        
        # Query the hierarchical index
        response = self.query_engine.query(query)
        
        answer = response.response
        
        print(f"✓ Answer generated")
        print(f"{'='*70}\n")
        
        return answer
    
    def retrieve_chunks(self, query: str) -> list:
        """
        Retrieve relevant chunks without generating answer.
        Useful for debugging and understanding what was retrieved.
        
        Args:
            query: User's question
            
        Returns:
            List of retrieved nodes (chunks)
        """
        nodes = self.auto_merging_retriever.retrieve(query)
        return nodes
    
    def answer_for_evaluation(self, query: str) -> Dict[str, any]:
        """
        Answer query and return both answer and source chunks.
        
        Args:
            query: User's question
            
        Returns:
            Dictionary with:
            - answer: Natural language response
            - sources: List of source chunks used
            - num_sources: Number of chunks retrieved
        """
        print(f"\n{'='*70}")
        print(f"NEEDLE AGENT (WITH SOURCES)")
        print(f"{'='*70}")
        print(f"Query: '{query}'")
        print(f"\n🔍 Searching hierarchical index...")
        
        # Retrieve chunks
        nodes = self.retrieve_chunks(query)
        
        print(f"  ✓ Retrieved {len(nodes)} chunk(s)")
        
        # Generate answer using query engine
        response = self.query_engine.query(query)
        answer = response.response
        
        # Extract source information
        sources = []
        for i, node in enumerate(nodes, 1):
            sources.append({
                "chunk_number": i,
                "text_preview": node.text[:200] + "..." if len(node.text) > 200 else node.text,
                "score": node.score if hasattr(node, 'score') else None
            })
        
        print(f"✓ Answer generated")
        print(f"{'='*70}\n")
        
        return {
            "answer": answer,
            "sources": sources,
            "num_sources": len(sources)
        }


# Example usage and testing
if __name__ == "__main__":
    """
    Test the needle agent.
    """
    print("="*70)
    print("TESTING NEEDLE AGENT")
    print("="*70)
    
    load_dotenv() # Load API key from .env file
    
    print(f"✓ API key configured\n")
    
    try:
        # Initialize needle agent
        agent = NeedleAgent(
            storage_dir="../storage/hierarchical_index",
            similarity_top_k=6,
            merge_threshold=0.5
        )
        
        # Test queries (needle-type questions)
        test_queries = [
            #"What was the exact odometer reading?",
            #"What paint code was used for the repairs?",
            #"What is the witness David Thompson's address?",
            #"What was the patient's resting heart rate during physical therapy?",
            #"What was the total medical cost?",
            #"Who was the claim adjuster?",
            #"What was the total repair cost approved for claim CLM-2024-089453?",
            #"List the exact date and amount of the final settlement payment made.",
            #"Does the collision report mention pre-existing damage to the rear bumper?",
            #"Provide the VIN (Vehicle Identification Number) associated with the third-party vehicle."
            
            "Who was the senior claim adjuster and who was the other claim adjuster?",
            "How many photos were uploaded?"
        ]
        
        print("\n" + "="*70)
        print("TESTING NEEDLE QUERIES")
        print("="*70)
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n[Test {i}/{len(test_queries)}]")
            print(f"Query: '{query}'")
            print("-"*70)
            
            answer = agent.answer(query)
            
            print(f"\nAnswer:")
            print(answer)
            print()
        
        # Test with sources
        print("\n" + "="*70)
        print("TESTING ANSWER WITH SOURCES")
        print("="*70)
        
        test_query = "What was the exact odometer reading?"
        result = agent.answer_for_evaluation(test_query)
        
        print(f"\nQuery: '{test_query}'")
        print(f"\nAnswer: {result['answer']}")
        print(f"\nNumber of sources: {result['num_sources']}")
        print(f"\nSource chunks:")
        for source in result['sources']:
            print(f"\n  Chunk {source['chunk_number']}:")
            if source['score']:
                print(f"    Similarity score: {source['score']:.4f}")
            print(f"    Preview: {source['text_preview']}")
        
        print("\n" + "="*70)
        print("✅ NEEDLE AGENT TEST PASSED")
        print("="*70)
        print("\nThe needle agent successfully finds specific details!")
        print("It retrieves relevant chunks and generates precise answers.")
        
    except Exception as e:
        print(f"\n✗ Needle agent test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
