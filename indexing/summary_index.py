"""
Summary Index Module
====================
Builds a summary index for high-level queries about the insurance claim.

Unlike the hierarchical index (which uses vector similarity search on chunks),
the summary index uses pre-computed summaries optimized for overview questions.

Index Strategy:
---------------
- Document-level summary: For "what happened" questions
- Timeline overview: For "when did X happen" questions  
- Section summaries: For specific section questions
- Key entities: For quick entity lookup

This enables fast responses to:
- "Summarize this claim"
- "What was the timeline?"
- "What was the outcome?"
- "Who was involved?"

Without needing to search through all chunks.

Design Decisions:
-----------------
- Use SummaryIndex (not VectorStoreIndex) for list-based retrieval
- Store summaries as separate documents with metadata
- Enable fast overview queries without full document search
"""

import os
from typing import Dict, List
from llama_index.core import (
    SummaryIndex,
    Document,
    StorageContext,
    load_index_from_storage
)
from llama_index.core.query_engine import RetrieverQueryEngine
from dotenv import load_dotenv

class SummaryIndexBuilder:
    """
    Builds and manages summary index for high-level queries.
    """
    
    def __init__(self, storage_dir: str = "../storage/summary_index"):
        """
        Initialize the summary index builder.
        
        Args:
            storage_dir: Directory to store/load the index
        """
        self.storage_dir = storage_dir
        
        # Create storage directory if it doesn't exist
        os.makedirs(storage_dir, exist_ok=True)
        
        print(f"✓ SummaryIndexBuilder initialized")
        print(f"  Storage directory: {storage_dir}")
    
    def build_index(self, summaries: Dict) -> SummaryIndex:
        """
        Build summary index from pre-computed summaries.
        
        The index contains:
        1. Document-level summary (overall claim summary)
        2. Timeline overview (key dates and events)
        3. Section summaries (individual chunk summaries)
        4. Key entities (people, amounts, dates, locations)
        
        Args:
            summaries: Dictionary from SummaryGenerator containing:
                      - document_summary
                      - timeline_overview
                      - chunk_summaries
                      - key_entities
                      
        Returns:
            SummaryIndex object
        """
        print(f"\n📚 Building summary index...")
        
        # Create documents from summaries
        summary_docs = []
        
        # 1. Add document-level summary
        doc_summary = Document(
            text=f"INSURANCE CLAIM OVERVIEW:\n{summaries['document_summary']}",
            metadata={
                "type": "document_summary",
                "priority": "high"
            }
        )
        summary_docs.append(doc_summary)
        print(f"  ✓ Added document summary")
        
        # 2. Add timeline overview
        timeline_doc = Document(
            text=f"CLAIM TIMELINE:\n{summaries['timeline_overview']}",
            metadata={
                "type": "timeline_overview",
                "priority": "high"
            }
        )
        summary_docs.append(timeline_doc)
        print(f"  ✓ Added timeline overview")
        
        # 3. Add key entities as a document
        entities_text = self._format_entities(summaries.get('key_entities', {}))
        entities_doc = Document(
            text=f"KEY ENTITIES:\n{entities_text}",
            metadata={
                "type": "entities",
                "priority": "medium"
            }
        )
        summary_docs.append(entities_doc)
        print(f"  ✓ Added key entities")
        
        # 4. Add individual section summaries
        for i, chunk_summary in enumerate(summaries['chunk_summaries'], 1):
            section_doc = Document(
                text=f"SECTION {i} SUMMARY:\n{chunk_summary}",
                metadata={
                    "type": "section_summary",
                    "section_number": i,
                    "priority": "low"
                }
            )
            summary_docs.append(section_doc)
        
        print(f"  ✓ Added {len(summaries['chunk_summaries'])} section summaries")
        
        # Build summary index
        # SummaryIndex uses list-based retrieval, not vector similarity
        summary_index = SummaryIndex.from_documents(summary_docs)
        
        print(f"✓ Summary index built successfully")
        print(f"  Total summary documents: {len(summary_docs)}")
        print(f"    - Document summary: 1")
        print(f"    - Timeline overview: 1")
        print(f"    - Key entities: 1")
        print(f"    - Section summaries: {len(summaries['chunk_summaries'])}")
        
        return summary_index
    
    def _format_entities(self, entities: Dict) -> str:
        """
        Format entities dictionary into readable text.
        
        Args:
            entities: Dictionary of entity types and values
            
        Returns:
            Formatted entity text
        """
        if not entities:
            return "No entities extracted."
        
        lines = []
        for entity_type, values in entities.items():
            if values:
                lines.append(f"{entity_type.upper()}: {', '.join(map(str, values))}")
        
        return "\n".join(lines) if lines else "No entities extracted."
    
    def save_index(self, summary_index: SummaryIndex):
        """
        Save the summary index to disk.
        
        Args:
            summary_index: Summary index to save
        """
        print(f"\n💾 Saving summary index...")
        print(f"  Storage directory: {self.storage_dir}")
        
        summary_index.storage_context.persist(persist_dir=self.storage_dir)
        
        print(f"✓ Summary index saved successfully")
    
    def load_index(self) -> SummaryIndex:
        """
        Load a previously saved summary index from disk.
        
        Returns:
            SummaryIndex object
            
        Raises:
            FileNotFoundError: If index doesn't exist
        """
        print(f"\n📂 Loading summary index...")
        print(f"  Storage directory: {self.storage_dir}")
        
        # Check if index exists
        if not os.path.exists(self.storage_dir):
            raise FileNotFoundError(
                f"No summary index found at {self.storage_dir}. "
                f"Please build the index first."
            )
        
        # Load storage context
        storage_context = StorageContext.from_defaults(
            persist_dir=self.storage_dir
        )
        
        # Load index
        summary_index = load_index_from_storage(storage_context)
        
        print(f"✓ Summary index loaded successfully")
        
        return summary_index
    
    def create_query_engine(self, summary_index: SummaryIndex):
        """
        Create a query engine from the summary index.
        
        The query engine is optimized for overview questions:
        - "Summarize this claim"
        - "What was the timeline?"
        - "What was the outcome?"
        
        Args:
            summary_index: Summary index
            
        Returns:
            Query engine for summary-based queries
        """
        query_engine = summary_index.as_query_engine(
            response_mode="tree_summarize"  # Best for summary queries
        )
        
        return query_engine


# Example usage and testing
if __name__ == "__main__":
    """
    Test the summary index builder.
    """
    print("="*70)
    print("TESTING SUMMARY INDEX BUILDER")
    print("="*70)
    
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    from indexing.document_loader import DocumentLoader
    from indexing.summary_generator import SummaryGenerator

    load_dotenv() # Load API key from .env file

    print(f"✓ API key configured")
    
    try:
        # Check if summaries already exist
        summaries_path = "../storage/summaries.json"
        
        if os.path.exists(summaries_path):
            print("\n[Step 1/3] Loading existing summaries...")
            generator = SummaryGenerator()
            summaries = generator.load_summaries(summaries_path)
        else:
            print("\n[Step 1/3] Generating new summaries...")
            # Load document
            pdf_path = "insurance_claim_timeline.pdf"
            loader = DocumentLoader(pdf_path)
            documents = loader.load()
            
            # Generate summaries
            generator = SummaryGenerator(max_chunks_to_process=5)  # Limit for testing
            summaries = generator.generate_summaries(documents)
            generator.save_summaries(summaries, summaries_path)
        
        # Step 2: Build summary index
        print("\n[Step 2/3] Building summary index...")
        index_builder = SummaryIndexBuilder(
            storage_dir="../storage/summary_index"
        )
        
        summary_index = index_builder.build_index(summaries)
        
        # Step 3: Save index
        print("\n[Step 3/3] Saving summary index...")
        index_builder.save_index(summary_index)
        
        # Test queries
        print("\n" + "="*70)
        print("TESTING SUMMARY QUERIES")
        print("="*70)
        
        query_engine = index_builder.create_query_engine(summary_index)
        
        test_queries = [
            "Provide a high-level summary of this insurance claim",
            "What was the timeline of major events?",
            "What was the final outcome and total amount?"
        ]
        
        for query in test_queries:
            print(f"\n🔍 Query: '{query}'")
            print("="*70)
            response = query_engine.query(query)
            print(f"\nResponse:\n{response.response}")
            print()
        
        print("="*70)
        print("✅ SUMMARY INDEX TEST PASSED")
        print("="*70)
        print(f"\nSummary index saved to: {index_builder.storage_dir}")
        print("Ready for high-level overview queries!")
        
    except Exception as e:
        print(f"\n✗ Summary index test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
