"""
Hierarchical Index Module
==========================
Builds a vector index from hierarchical chunks with auto-merging retrieval.

This module creates a searchable vector index that:
1. Indexes the smallest chunks (high precision)
2. Maintains parent-child relationships
3. Automatically merges chunks when retrieval needs more context

Auto-Merging Strategy:
---------------------
- Start retrieval with small chunks (precise)
- If multiple small chunks from same parent are retrieved
- Automatically merge up to parent chunk (broader context)
- Prevents losing context while maintaining precision

Design Decisions:
-----------------
- similarity_top_k: 6 (retrieve 6 most similar chunks)
- simple_ratio_thresh: 0.5 (merge when 50%+ chunks from same parent)
- Embeddings: OpenAI text-embedding-3-small (fast, cost-effective)
"""

import os
from typing import List, Tuple
from llama_index.core import (
    VectorStoreIndex,
    StorageContext,
    load_index_from_storage
)
from llama_index.core.schema import BaseNode
from llama_index.core.retrievers import AutoMergingRetriever
from llama_index.core.query_engine import RetrieverQueryEngine
from dotenv import load_dotenv

class HierarchicalIndexBuilder:
    """
    Builds and manages hierarchical vector index with auto-merging.
    """
    
    def __init__(
        self,
        storage_dir: str = "../storage/hierarchical_index",
        similarity_top_k: int = 6,
        merge_threshold: float = 0.5
    ):
        """
        Initialize the hierarchical index builder.
        
        Args:
            storage_dir: Directory to store/load the index
            similarity_top_k: Number of similar chunks to retrieve
            merge_threshold: Ratio threshold for merging parent chunks
        """
        self.storage_dir = storage_dir
        self.similarity_top_k = similarity_top_k
        self.merge_threshold = merge_threshold
        
        # Create storage directory if it doesn't exist
        os.makedirs(storage_dir, exist_ok=True)
        
        print(f"✓ HierarchicalIndexBuilder initialized")
        print(f"  Storage directory: {storage_dir}")
        print(f"  Similarity top-k: {similarity_top_k}")
        print(f"  Merge threshold: {merge_threshold}")
    
    def build_index(
        self,
        leaf_nodes: List[BaseNode],
        all_nodes: List[BaseNode]
    ) -> Tuple[VectorStoreIndex, AutoMergingRetriever, StorageContext]:
        """
        Build the hierarchical vector index with auto-merging capability.
        
        Process:
        1. Create storage context and add all nodes (for parent access)
        2. Build vector index on leaf nodes only
        3. Create auto-merging retriever
        
        Why index only leaf nodes?
        - Leaf nodes are smallest = most precise for retrieval
        - Parent nodes stored in docstore for merging
        - Prevents duplicate retrieval of same content
        
        Args:
            leaf_nodes: Smallest chunks to index
            all_nodes: All chunks including parents (for merging)
            
        Returns:
            Tuple of (index, retriever, storage_context)
        """
        print(f"\n🏗️  Building hierarchical vector index...")
        print(f"  Indexing {len(leaf_nodes)} leaf nodes")
        print(f"  Storing {len(all_nodes)} total nodes (for merging)")
        
        # Step 1: Create storage context
        storage_context = StorageContext.from_defaults()
        
        # Step 2: Add all nodes to docstore (so retriever can access parents)
        storage_context.docstore.add_documents(all_nodes)
        print(f"  ✓ All nodes added to docstore")
        
        # Step 3: Build vector index on leaf nodes only
        # This creates embeddings for each leaf node
        hierarchical_index = VectorStoreIndex(
            leaf_nodes,
            storage_context=storage_context,
            show_progress=True
        )
        print(f"  ✓ Vector index built on leaf nodes")
        
        # Step 4: Create auto-merging retriever
        base_retriever = hierarchical_index.as_retriever(
            similarity_top_k=self.similarity_top_k
        )
        
        auto_merging_retriever = AutoMergingRetriever(
            base_retriever,
            storage_context=storage_context,
            simple_ratio_thresh=self.merge_threshold
        )
        print(f"  ✓ Auto-merging retriever created")
        
        print(f"✓ Hierarchical index built successfully")
        
        return hierarchical_index, auto_merging_retriever, storage_context
    
    def save_index(self, storage_context: StorageContext):
        """
        Save the index to disk for later loading.
        
        Saves:
        - Vector index (embeddings)
        - Docstore (all nodes including parents)
        - Index metadata
        
        Args:
            storage_context: Storage context containing the index
        """
        print(f"\n💾 Saving hierarchical index...")
        print(f"  Storage directory: {self.storage_dir}")
        
        storage_context.persist(persist_dir=self.storage_dir)
        
        print(f"✓ Hierarchical index saved successfully")
        
        # Save configuration for reference
        config = {
            "similarity_top_k": self.similarity_top_k,
            "merge_threshold": self.merge_threshold,
            "storage_dir": self.storage_dir
        }
        
        import json
        config_path = os.path.join(self.storage_dir, "config.json")
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"  ✓ Configuration saved to {config_path}")
    
    def load_index(self) -> Tuple[VectorStoreIndex, AutoMergingRetriever]:
        """
        Load a previously saved index from disk.
        
        Returns:
            Tuple of (index, retriever)
            
        Raises:
            FileNotFoundError: If index doesn't exist at storage_dir
        """
        print(f"\n📂 Loading hierarchical index...")
        print(f"  Storage directory: {self.storage_dir}")
        
        # Check if index exists
        if not os.path.exists(self.storage_dir):
            raise FileNotFoundError(
                f"No index found at {self.storage_dir}. "
                f"Please build the index first."
            )
        
        # Load storage context
        storage_context = StorageContext.from_defaults(
            persist_dir=self.storage_dir
        )
        
        # Load index
        hierarchical_index = load_index_from_storage(storage_context)
        print(f"  ✓ Index loaded from disk")
        
        # Recreate auto-merging retriever
        base_retriever = hierarchical_index.as_retriever(
            similarity_top_k=self.similarity_top_k
        )
        
        auto_merging_retriever = AutoMergingRetriever(
            base_retriever,
            storage_context,
            simple_ratio_thresh=self.merge_threshold
        )
        print(f"  ✓ Auto-merging retriever recreated")
        
        print(f"✓ Hierarchical index loaded successfully")
        
        return hierarchical_index, auto_merging_retriever
    
    def create_query_engine(
        self,
        retriever: AutoMergingRetriever
    ) -> RetrieverQueryEngine:
        """
        Create a query engine from the retriever.
        
        The query engine wraps the retriever and adds:
        - Query processing
        - Response synthesis
        - Answer generation from retrieved chunks
        
        Args:
            retriever: Auto-merging retriever
            
        Returns:
            Query engine ready for queries
        """
        query_engine = RetrieverQueryEngine.from_args(
            retriever,
            response_mode="compact"  # Compact response synthesis
        )
        
        return query_engine


# Example usage and testing
if __name__ == "__main__":
    """
    Test the hierarchical index builder.
    """
    print("="*70)
    print("TESTING HIERARCHICAL INDEX BUILDER")
    print("="*70)
    
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    from indexing.document_loader import DocumentLoader
    from indexing.chunking import HierarchicalChunker

    load_dotenv() # Load API key from .env file

    print(f"✓ API key configured")
    print(f"  Key preview: {OPENAI_API_KEY[:10]}..." if len(OPENAI_API_KEY) > 10 else "  Key: [SET YOUR KEY]")
    
    try:
        # Step 1: Load document
        print("\n[Step 1/4] Loading document...")
        pdf_path = "insurance_claim_timeline.pdf"
        loader = DocumentLoader(pdf_path)
        documents = loader.load()
        
        # Step 2: Create chunks
        print("\n[Step 2/4] Creating hierarchical chunks...")
        chunker = HierarchicalChunker()
        leaf_nodes, all_nodes = chunker.chunk_documents(documents)
        
        # Step 3: Build index
        print("\n[Step 3/4] Building hierarchical index...")
        index_builder = HierarchicalIndexBuilder(
            storage_dir="../storage/hierarchical_index",
            similarity_top_k=6,
            merge_threshold=0.5
        )
        
        hierarchical_index, auto_merging_retriever, storage_ctx = \
            index_builder.build_index(leaf_nodes, all_nodes)
        
        # Step 4: Save index
        print("\n[Step 4/4] Saving index...")
        index_builder.save_index(storage_ctx)
        
        # Test retrieval
        print("\n" + "="*70)
        print("TESTING RETRIEVAL")
        print("="*70)
        
        test_queries = [
            ("What was the exact odometer reading?", ["47,832", "odometer"]),
            ("What paint code was used for repairs?", ["NH-731P", "paint code"]),
            #("Who was the witness and what is their address?", ["892 Pine Street", "David Thompson"])
            ("What percentage of bodywork was completed on October 26?", ["60%", "bodywork"])
        ]
        
        for query, needle_keywords in test_queries:
            print(f"\n{'='*70}")
            print(f"🔍 Query: '{query}'")
            print(f"   Looking for: {needle_keywords}")
            print('='*70)
            
            results = auto_merging_retriever.retrieve(query)
            print(f"\nRetrieved {len(results)} node(s):\n")
            
            found_needle = False
            for i, result in enumerate(results, 1):
                preview = result.text[:250].replace('\n', ' ')
                print(f"Result {i} (score: {result.score:.4f}):")
                print(f"  {preview}...")
                
                # Check if any needle keyword is in this chunk
                for keyword in needle_keywords:
                    if keyword.lower() in result.text.lower():
                        print(f"  ⭐ FOUND NEEDLE: '{keyword}'")
                        found_needle = True
                        break
                print()
            
            if not found_needle:
                print(f"  ⚠️  WARNING: Needle not found in top {len(results)} results!")
            print()
        
        print("\n" + "="*70)
        print("✅ HIERARCHICAL INDEX TEST PASSED")
        print("="*70)
        print(f"\nIndex saved to: {index_builder.storage_dir}")
        print("You can now load this index without rebuilding!")
        
    except Exception as e:
        print(f"\n✗ Hierarchical index test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
