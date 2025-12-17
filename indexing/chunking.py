"""
Chunking Module
===============
Creates hierarchical chunks from insurance claim documents.
Implements a 3-level hierarchy (Large → Medium → Small) with overlap
to enable auto-merging retrieval.

Design Decisions:
-----------------
- Large chunks: 1024 tokens (broad context)
- Medium chunks: 512 tokens (balanced context)
- Small chunks: 256 tokens (precise retrieval)
- Overlap: 20 tokens (prevents boundary information loss)
- Hierarchy depth: 3 levels (optimal for auto-merging)

Why These Sizes?
- 256 tokens (~190 words): Good for finding specific facts
- 512 tokens (~380 words): Provides surrounding context
- 1024 tokens (~760 words): Full context for complex queries
- 20 token overlap: Ensures continuity without excessive redundancy
"""

from typing import List, Tuple
from llama_index.core import Document
from llama_index.core.node_parser import HierarchicalNodeParser
from llama_index.core.schema import BaseNode


class HierarchicalChunker:
    """
    Creates hierarchical chunks with multiple granularity levels.
    """
    
    def __init__(
        self,
        chunk_sizes: List[int] = [1024, 512, 256],
        chunk_overlap: int = 20
    ):
        """
        Initialize the hierarchical chunker.
        
        Args:
            chunk_sizes: List of chunk sizes from large to small (in tokens)
            chunk_overlap: Number of tokens to overlap between chunks
        """
        self.chunk_sizes = chunk_sizes
        self.chunk_overlap = chunk_overlap
        
        # Create the hierarchical node parser
        self.parser = HierarchicalNodeParser.from_defaults(
            chunk_sizes=chunk_sizes,
            chunk_overlap=chunk_overlap
        )
        
        print(f"✓ HierarchicalChunker initialized")
        print(f"  Chunk sizes: {chunk_sizes} tokens")
        print(f"  Overlap: {chunk_overlap} tokens")
        print(f"  Hierarchy levels: {len(chunk_sizes)}")
    
    def chunk_documents(
        self, 
        documents: List[Document]
    ) -> Tuple[List[BaseNode], List[BaseNode]]:
        """
        Create hierarchical chunks from documents.
        
        This creates a parent-child hierarchy where:
        - Level 0 (largest): 1024-token chunks
        - Level 1 (medium): 512-token chunks (children of Level 0)
        - Level 2 (smallest): 256-token chunks (children of Level 1)
        
        Each chunk maintains references to its parent, enabling
        auto-merging during retrieval.
        
        Args:
            documents: List of Document objects to chunk
            
        Returns:
            Tuple of (leaf_nodes, all_nodes)
            - leaf_nodes: Only the smallest chunks (for indexing)
            - all_nodes: All chunks including parents (for auto-merging)
        """
        print(f"\n🔪 Creating hierarchical chunks...")
        print(f"  Processing {len(documents)} document(s)")
        
        # Parse documents into hierarchical nodes
        all_nodes = self.parser.get_nodes_from_documents(documents)
        
        # Separate leaf nodes (smallest chunks) from parent nodes
        leaf_nodes = self._get_leaf_nodes(all_nodes)
        
        # Log statistics
        print(f"✓ Hierarchical chunking complete")
        print(f"  Total nodes (all levels): {len(all_nodes)}")
        print(f"  Leaf nodes (smallest chunks): {len(leaf_nodes)}")
        print(f"  Parent nodes: {len(all_nodes) - len(leaf_nodes)}")
        
        # Show hierarchy breakdown
        self._print_hierarchy_stats(all_nodes)
        
        # Show sample chunk
        if leaf_nodes:
            self._print_sample_chunk(leaf_nodes[0])
        
        return leaf_nodes, all_nodes
    
    def _get_leaf_nodes(self, nodes: List[BaseNode]) -> List[BaseNode]:
        """
        Extract only the leaf nodes (smallest chunks) from all nodes.
        
        Leaf nodes are those without children - they represent the
        finest granularity of chunking.
        
        Args:
            nodes: All nodes including parents and leaves
            
        Returns:
            List of leaf nodes only
        """
        from llama_index.core.node_parser import get_leaf_nodes
        return get_leaf_nodes(nodes)
    
    def _print_hierarchy_stats(self, nodes: List[BaseNode]):
        """
        Print statistics about the chunk hierarchy.
        
        Args:
            nodes: All nodes to analyze
        """
        # Count nodes at each level by chunk size
        size_counts = {}
        for node in nodes:
            # Estimate chunk level by text length
            text_len = len(node.text)
            if text_len > 3000:  # Approximate 1024 tokens
                level = "Large (1024)"
            elif text_len > 1500:  # Approximate 512 tokens
                level = "Medium (512)"
            else:
                level = "Small (256)"
            
            size_counts[level] = size_counts.get(level, 0) + 1
        
        print(f"\n  Hierarchy breakdown:")
        for level, count in sorted(size_counts.items(), reverse=True):
            print(f"    {level} chunks: {count}")
    
    def _print_sample_chunk(self, node: BaseNode):
        """
        Print information about a sample chunk.
        
        Args:
            node: Sample node to display
        """
        print(f"\n  Sample chunk (leaf node):")
        print(f"    ID: {node.node_id[:30]}...")
        print(f"    Text length: {len(node.text)} characters")
        print(f"    Word count: ~{len(node.text.split())} words")
        
        # Show parent relationship if exists
        parent_id = node.relationships.get("parent")
        if parent_id:
            print(f"    Parent ID: {str(parent_id)[:30]}...")
        else:
            print(f"    Parent ID: None (root level)")
        
        # Show preview
        preview = node.text[:150].replace('\n', ' ')
        print(f"    Preview: {preview}...")
    
    def get_chunk_statistics(
        self, 
        leaf_nodes: List[BaseNode],
        all_nodes: List[BaseNode]
    ) -> dict:
        """
        Get detailed statistics about the chunks.
        
        Args:
            leaf_nodes: Leaf nodes (smallest chunks)
            all_nodes: All nodes including parents
            
        Returns:
            Dictionary with chunk statistics
        """
        # Calculate statistics
        total_chars = sum(len(node.text) for node in leaf_nodes)
        total_words = sum(len(node.text.split()) for node in leaf_nodes)
        
        stats = {
            "total_nodes": len(all_nodes),
            "leaf_nodes": len(leaf_nodes),
            "parent_nodes": len(all_nodes) - len(leaf_nodes),
            "total_characters": total_chars,
            "total_words": total_words,
            "avg_chars_per_leaf": total_chars // len(leaf_nodes) if leaf_nodes else 0,
            "avg_words_per_leaf": total_words // len(leaf_nodes) if leaf_nodes else 0,
            "chunk_sizes": self.chunk_sizes,
            "chunk_overlap": self.chunk_overlap
        }
        
        return stats


# Example usage and testing
if __name__ == "__main__":
    """
    Test the chunker independently.
    """
    print("="*70)
    print("TESTING HIERARCHICAL CHUNKER")
    print("="*70)
    
    # Import document loader
    import sys
    import os
    # Add parent directory to path to import document_loader
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    from indexing.document_loader import DocumentLoader
    
    try:
        # Step 1: Load document
        pdf_path = "insurance_claim_timeline.pdf"
        loader = DocumentLoader(pdf_path)
        documents = loader.load()
        
        # Step 2: Create chunks
        chunker = HierarchicalChunker(
            chunk_sizes=[1024, 512, 256],
            chunk_overlap=20
        )
        
        leaf_nodes, all_nodes = chunker.chunk_documents(documents)
        
        # Step 3: Get statistics
        stats = chunker.get_chunk_statistics(leaf_nodes, all_nodes)
        
        print("\n📊 Chunk Statistics:")
        for key, value in stats.items():
            print(f"  {key}: {value}")
        
        # Step 4: Test parent-child relationships
        print("\n🔗 Testing parent-child relationships:")
        if leaf_nodes:
            sample_leaf = leaf_nodes[0]
            print(f"  Sample leaf node ID: {sample_leaf.node_id[:30]}...")
            
            parent_ref = sample_leaf.relationships.get("parent")
            if parent_ref:
                print(f"  Has parent: Yes")
                print(f"  Parent ID: {str(parent_ref)[:30]}...")
            else:
                print(f"  Has parent: No (root level)")
        
        print("\n✅ Chunker test PASSED")
        
    except Exception as e:
        print(f"\n✗ Chunker test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
