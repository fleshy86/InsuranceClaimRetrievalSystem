"""
Document Loader Module
======================
Handles loading of insurance claim PDF documents and converts them
into LlamaIndex Document objects for further processing.

Responsibilities:
- Load PDF files from disk
- Extract text content
- Create Document objects with metadata
- Handle errors gracefully
"""

import os
from typing import List
from llama_index.core import Document, SimpleDirectoryReader


class DocumentLoader:
    """
    Loads insurance claim documents from PDF files.
    """
    
    def __init__(self, pdf_path: str):
        """
        Initialize the document loader.
        
        Args:
            pdf_path: Path to the insurance claim PDF file
            
        Raises:
            FileNotFoundError: If PDF file doesn't exist
        """
        self.pdf_path = pdf_path
        
        # Validate file exists
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        # Validate it's a PDF
        if not pdf_path.lower().endswith('.pdf'):
            raise ValueError(f"File must be a PDF: {pdf_path}")
        
        print(f"✓ DocumentLoader initialized")
        print(f"  PDF path: {pdf_path}")
    
    def load(self) -> List[Document]:
        """
        Load the PDF document and convert to LlamaIndex Documents.
        
        Returns:
            List of Document objects containing the claim text
            
        Raises:
            Exception: If document loading fails
        """
        print(f"\n📄 Loading document: {self.pdf_path}")
        
        try:
            # Use SimpleDirectoryReader to load PDF
            # This handles PDF parsing automatically
            documents = SimpleDirectoryReader(
                input_files=[self.pdf_path]
            ).load_data()
            
            # Add metadata to documents
            for i, doc in enumerate(documents):
                doc.metadata.update({
                    "source": self.pdf_path,
                    "document_type": "insurance_claim",
                    "page_number": i + 1
                })
            
            # Log statistics
            total_chars = sum(len(doc.text) for doc in documents)
            total_words = sum(len(doc.text.split()) for doc in documents)
            
            print(f"✓ Document loaded successfully")
            print(f"  Pages: {len(documents)}")
            print(f"  Total characters: {total_chars:,}")
            print(f"  Total words: {total_words:,}")
            print(f"  Average chars per page: {total_chars // len(documents):,}")
            
            return documents
            
        except Exception as e:
            print(f"✗ Error loading document: {str(e)}")
            raise
    
    def get_document_info(self, documents: List[Document]) -> dict:
        """
        Get information about loaded documents.
        
        Args:
            documents: List of Document objects
            
        Returns:
            Dictionary with document statistics
        """
        if not documents:
            return {
                "num_documents": 0,
                "total_chars": 0,
                "total_words": 0
            }
        
        total_chars = sum(len(doc.text) for doc in documents)
        total_words = sum(len(doc.text.split()) for doc in documents)
        
        return {
            "num_documents": len(documents),
            "total_chars": total_chars,
            "total_words": total_words,
            "avg_chars_per_doc": total_chars // len(documents),
            "avg_words_per_doc": total_words // len(documents),
            "source": self.pdf_path
        }


# Example usage and testing
if __name__ == "__main__":
    """
    Test the document loader independently.
    """
    print("="*70)
    print("TESTING DOCUMENT LOADER")
    print("="*70)
    
    # Test loading the insurance claim PDF
    pdf_path = "insurance_claim_timeline.pdf"
    
    try:
        # Initialize loader
        loader = DocumentLoader(pdf_path)
        
        # Load documents
        documents = loader.load()
        
        # Get document info
        info = loader.get_document_info(documents)
        
        print("\n📊 Document Information:")
        for key, value in info.items():
            print(f"  {key}: {value}")
        
        # Show sample text
        if documents:
            print(f"\n📝 Sample text (first 300 characters):")
            print(f"  {documents[0].text[:300]}...")
        
        print("\n✅ Document loader test PASSED")
        
    except Exception as e:
        print(f"\n✗ Document loader test FAILED: {str(e)}")
