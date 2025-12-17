"""
Build Indexes Script
====================
Orchestrates the complete indexing pipeline for insurance claim documents.

This script:
1. Loads the insurance claim PDF
2. Creates hierarchical chunks
3. Builds hierarchical index (for needle queries)
4. Generates summaries using MapReduce
5. Builds summary index (for overview queries)
6. Saves both indexes to disk

Smart Checking:
- Detects if indexes already exist
- Skips building if already present
- Can force rebuild with --force flag

Usage:
    python build_indexes.py                          # Build if needed
    python build_indexes.py --force                  # Force rebuild
    python build_indexes.py --pdf path/to/claim.pdf  # Use different PDF
"""

import os
import argparse
from indexing.document_loader import DocumentLoader
from indexing.chunking import HierarchicalChunker
from indexing.hierarchical_index import HierarchicalIndexBuilder
from indexing.summary_generator import SummaryGenerator
from indexing.summary_index import SummaryIndexBuilder
from dotenv import load_dotenv

def check_index_exists(storage_dir: str) -> bool:
    """
    Check if an index exists at the given directory.
    
    Args:
        storage_dir: Directory where index should be stored
        
    Returns:
        True if index exists, False otherwise
    """
    # Check if directory exists and contains index files
    if not os.path.exists(storage_dir):
        return False
    
    # Check for key index files
    required_files = ['docstore.json', 'default__vector_store.json']
    for file in required_files:
        file_path = os.path.join(storage_dir, file)
        if not os.path.exists(file_path):
            return False
    
    return True


def build_hierarchical_index(pdf_path: str, force_rebuild: bool = False):
    """
    Build hierarchical index if it doesn't exist or force rebuild.
    
    Args:
        pdf_path: Path to PDF file
        force_rebuild: Force rebuild even if index exists
        
    Returns:
        Tuple of (hierarchical_index, auto_merging_retriever, storage_context)
    """
    storage_dir = "./storage/hierarchical_index"
    
    # Check if already exists
    if check_index_exists(storage_dir) and not force_rebuild:
        print("\n" + "="*70)
        print("HIERARCHICAL INDEX STATUS")
        print("="*70)
        print(f"✓ Hierarchical index already exists at: {storage_dir}")
        print("  Skipping build (use --force to rebuild)")
        
        # Load existing index
        index_builder = HierarchicalIndexBuilder(storage_dir=storage_dir)
        hier_index, retriever = index_builder.load_index()
        
        return hier_index, retriever, None
    
    # Build from scratch
    print("\n" + "="*70)
    print("BUILDING HIERARCHICAL INDEX")
    print("="*70)
    
    if force_rebuild:
        print("⚠️  Force rebuild enabled - rebuilding existing index")
    
    # Step 1: Load document
    print("\n[Step 1/4] Loading document...")
    loader = DocumentLoader(pdf_path)
    documents = loader.load()
    
    # Step 2: Create hierarchical chunks
    print("\n[Step 2/4] Creating hierarchical chunks...")
    chunker = HierarchicalChunker(
        chunk_sizes=[1024, 512, 256],
        chunk_overlap=20
    )
    leaf_nodes, all_nodes = chunker.chunk_documents(documents)
    
    # Step 3: Build hierarchical index
    print("\n[Step 3/4] Building hierarchical index with auto-merging...")
    index_builder = HierarchicalIndexBuilder(
        storage_dir=storage_dir,
        similarity_top_k=6,
        merge_threshold=0.5
    )
    hier_index, retriever, storage_ctx = index_builder.build_index(
        leaf_nodes, all_nodes
    )
    
    # Step 4: Save index
    print("\n[Step 4/4] Saving hierarchical index...")
    index_builder.save_index(storage_ctx)
    
    print("\n✅ Hierarchical index built successfully!")
    
    return hier_index, retriever, storage_ctx


def build_summary_index(pdf_path: str, force_rebuild: bool = False):
    """
    Build summary index if it doesn't exist or force rebuild.
    
    Args:
        pdf_path: Path to PDF file
        force_rebuild: Force rebuild even if index exists
        
    Returns:
        SummaryIndex object
    """
    storage_dir = "./storage/summary_index"
    summaries_path = "./storage/summaries.json"
    
    # Check if already exists
    if check_index_exists(storage_dir) and not force_rebuild:
        print("\n" + "="*70)
        print("SUMMARY INDEX STATUS")
        print("="*70)
        print(f"✓ Summary index already exists at: {storage_dir}")
        print("  Skipping build (use --force to rebuild)")
        
        # Load existing index
        index_builder = SummaryIndexBuilder(storage_dir=storage_dir)
        summ_index = index_builder.load_index()
        
        return summ_index
    
    # Build from scratch
    print("\n" + "="*70)
    print("BUILDING SUMMARY INDEX")
    print("="*70)
    
    if force_rebuild:
        print("⚠️  Force rebuild enabled - rebuilding existing index")
    
    # Step 1: Load document
    print("\n[Step 1/4] Loading document...")
    loader = DocumentLoader(pdf_path)
    documents = loader.load()
    
    # Step 2: Generate summaries (MapReduce)
    print("\n[Step 2/4] Generating summaries (MapReduce)...")
    generator = SummaryGenerator(
        model="gpt-4o-mini",
        chunk_size=2000,
        max_chunks_to_process=10
    )
    summaries = generator.generate_summaries(documents)
    generator.save_summaries(summaries, summaries_path)
    
    # Step 3: Build summary index
    print("\n[Step 3/4] Building summary index...")
    index_builder = SummaryIndexBuilder(storage_dir=storage_dir)
    summ_index = index_builder.build_index(summaries)
    
    # Step 4: Save index
    print("\n[Step 4/4] Saving summary index...")
    index_builder.save_index(summ_index)
    
    print("\n✅ Summary index built successfully!")
    
    return summ_index


def main():
    """
    Main function to build both indexes.
    """
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Build hierarchical and summary indexes for insurance claim retrieval"
    )
    parser.add_argument(
        "--pdf",
        type=str,
        default="insurance_claim_timeline.pdf",
        help="Path to insurance claim PDF file (default: insurance_claim_timeline.pdf)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rebuild indexes even if they already exist"
    )
    parser.add_argument(
        "--hierarchical-only",
        action="store_true",
        help="Build only hierarchical index"
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Build only summary index"
    )
    
    args = parser.parse_args()

    load_dotenv() # Load API key from .env file

    # Banner
    print("="*70)
    print("INSURANCE CLAIM INDEXING PIPELINE")
    print("="*70)
    print(f"PDF: {args.pdf}")
    print(f"Force rebuild: {args.force}")
    print("="*70)
    
    # Validate PDF exists
    if not os.path.exists(args.pdf):
        print(f"\n✗ ERROR: PDF file not found: {args.pdf}")
        print("Please check the file path and try again.")
        return
    
    try:
        # Build hierarchical index
        if not args.summary_only:
            hier_index, retriever, storage_ctx = build_hierarchical_index(
                args.pdf, 
                force_rebuild=args.force
            )
        
        # Build summary index
        if not args.hierarchical_only:
            summ_index = build_summary_index(
                args.pdf,
                force_rebuild=args.force
            )
        
        # Final summary
        print("\n" + "="*70)
        print("✅ INDEXING PIPELINE COMPLETE")
        print("="*70)
        print("\nIndexes ready at:")
        if not args.summary_only:
            print("  • Hierarchical Index: ./storage/hierarchical_index/")
        if not args.hierarchical_only:
            print("  • Summary Index: ./storage/summary_index/")
        print("\nYou can now use these indexes for querying!")
        print("Next step: Run main.py to start the agent system")
        
    except Exception as e:
        print(f"\n✗ ERROR: Indexing pipeline failed")
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return


if __name__ == "__main__":
    main()
