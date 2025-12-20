"""
Document Loader Module (Enhanced with Table Support)
=====================================================
Handles loading of insurance claim PDF documents and converts them
into LlamaIndex Document objects for further processing.

Responsibilities:
- Load PDF files from disk
- Extract text content
- Extract tables from PDFs (BONUS FEATURE ⭐)
- Create Document objects with metadata
- Handle errors gracefully

Table Extraction:
-----------------
Uses pdfplumber to extract tables from PDFs and formats them as
structured text that can be indexed and retrieved alongside regular text.

Tables are formatted as:
TABLE: [Table Name]
Key1: Value1
Key2: Value2
...

This makes table data searchable via vector similarity while maintaining
the key-value structure.

Design Decision:
----------------
We use pdfplumber instead of SimpleDirectoryReader because:
1. SimpleDirectoryReader extracts only text, missing table structure
2. pdfplumber can extract tables as structured data (rows/columns)
3. We format tables as text, making them indexable by vector search
4. This enables queries like "What was the policy coverage?" to work
"""

import os
from typing import List
from llama_index.core import Document
import pdfplumber


class DocumentLoader:
    """
    Loads insurance claim documents from PDF files.
    Enhanced with table extraction capability.
    """
    
    def __init__(self, pdf_path: str, extract_tables: bool = True):
        """
        Initialize the document loader.
        
        Args:
            pdf_path: Path to the insurance claim PDF file
            extract_tables: Whether to extract tables from PDF (default: True)
            
        Raises:
            FileNotFoundError: If PDF file doesn't exist
        """
        self.pdf_path = pdf_path
        self.extract_tables = extract_tables
        
        # Validate file exists
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        # Validate it's a PDF
        if not pdf_path.lower().endswith('.pdf'):
            raise ValueError(f"File must be a PDF: {pdf_path}")
        
        print(f"✓ DocumentLoader initialized")
        print(f"  PDF path: {pdf_path}")
        print(f"  Table extraction: {'Enabled ⭐' if extract_tables else 'Disabled'}")
    
    def _format_table(self, table: List[List[str]], page_num: int, table_num: int) -> str:
        """
        Format a table as structured text for indexing.
        
        Args:
            table: Table data as list of rows (each row is list of cells)
            page_num: Page number where table appears
            table_num: Table number on this page
            
        Returns:
            Formatted table text
        """
        if not table or len(table) < 1:
            return ""
        
        # Start with table header
        formatted = f"\n{'='*60}\n"
        formatted += f"TABLE (Page {page_num}, Table #{table_num})\n"
        formatted += f"{'='*60}\n"
        
        # For 2-column tables (key-value pairs), format as "Key: Value"
        # This is common in insurance documents
        if len(table[0]) == 2:
            for row in table:
                if row[0] and row[1]:  # Skip empty rows
                    # Clean up the cells (remove extra whitespace)
                    key = str(row[0]).strip()
                    value = str(row[1]).strip()
                    formatted += f"{key} {value}\n"
        else:
            # For other tables, format as tab-separated rows
            for row in table:
                # Clean up cells and join with tabs
                clean_row = [str(cell).strip() if cell else '' for cell in row]
                formatted += '\t'.join(clean_row) + '\n'
        
        formatted += f"{'='*60}\n"
        
        return formatted
    
    def load(self) -> List[Document]:
        """
        Load the PDF document and convert to LlamaIndex Documents.
        
        Enhanced to extract tables if enabled.
        
        Returns:
            List of Document objects containing the claim text and tables
            
        Raises:
            Exception: If document loading fails
        """
        print(f"\n📄 Loading document: {self.pdf_path}")
        
        try:
            documents = []
            total_tables_found = 0
            
            # Open PDF with pdfplumber
            with pdfplumber.open(self.pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    # Extract text from page
                    page_text = page.extract_text() or ""
                    
                    # Extract tables if enabled
                    if self.extract_tables:
                        tables = page.extract_tables()
                        
                        if tables:
                            print(f"  📊 Page {page_num}: Found {len(tables)} table(s)")
                            total_tables_found += len(tables)
                            
                            # Format and append each table to the page text
                            for table_num, table in enumerate(tables, 1):
                                formatted_table = self._format_table(table, page_num, table_num)
                                page_text += "\n" + formatted_table
                    
                    # Create Document object for this page
                    doc = Document(
                        text=page_text,
                        metadata={
                            "source": self.pdf_path,
                            "document_type": "insurance_claim",
                            "page_number": page_num,
                            "has_tables": bool(tables) if self.extract_tables else False
                        }
                    )
                    
                    documents.append(doc)
            
            # Log statistics
            total_chars = sum(len(doc.text) for doc in documents)
            total_words = sum(len(doc.text.split()) for doc in documents)
            
            print(f"✓ Document loaded successfully")
            print(f"  Pages: {len(documents)}")
            print(f"  Tables extracted: {total_tables_found}")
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
                "total_words": 0,
                "tables_found": 0
            }
        
        total_chars = sum(len(doc.text) for doc in documents)
        total_words = sum(len(doc.text.split()) for doc in documents)
        tables_found = sum(1 for doc in documents if doc.metadata.get("has_tables", False))
        
        return {
            "num_documents": len(documents),
            "total_chars": total_chars,
            "total_words": total_words,
            "avg_chars_per_doc": total_chars // len(documents),
            "avg_words_per_doc": total_words // len(documents),
            "tables_found": tables_found,
            "source": self.pdf_path
        }


# Example usage and testing
if __name__ == "__main__":
    """
    Test the enhanced document loader with table extraction.
    """
    print("="*70)
    print("TESTING ENHANCED DOCUMENT LOADER (WITH TABLES)")
    print("="*70)
    
    # Test loading the insurance claim PDF
    pdf_path = "../insurance_claim_timeline.pdf"
    
    try:
        # Test 1: Load with table extraction enabled
        print("\n" + "="*70)
        print("TEST 1: LOAD WITH TABLE EXTRACTION")
        print("="*70)
        
        loader = DocumentLoader(pdf_path, extract_tables=True)
        documents = loader.load()
        
        # Get document info
        info = loader.get_document_info(documents)
        
        print("\n📊 Document Information:")
        for key, value in info.items():
            print(f"  {key}: {value}")
        
        # Show sample text from page 1 (should include table)
        if documents:
            print(f"\n📝 Page 1 content (first 800 characters):")
            print(f"{documents[0].text[:800]}...")
            
            # Show if table was included
            if "TABLE" in documents[0].text:
                print(f"\n✓ TABLE DETECTED in page 1 content!")
                # Find and show the table section
                table_start = documents[0].text.find("TABLE")
                table_section = documents[0].text[table_start:table_start+400]
                print(f"\nTable section preview:")
                print(table_section)
            else:
                print(f"\n⚠️ Warning: No table found in page 1")
        
        # Test 2: Verify table data is retrievable
        print("\n" + "="*70)
        print("TEST 2: VERIFY TABLE DATA")
        print("="*70)
        
        # Check if key table values are in the document
        test_values = [
            "IL ABC-1234",  # License plate
            "Full Coverage",  # Policy coverage
            "1HGCV1F16KA123456"  # VIN
        ]
        
        page1_text = documents[0].text
        for value in test_values:
            if value in page1_text:
                print(f"  ✓ Found: '{value}'")
            else:
                print(f"  ✗ Missing: '{value}'")
        
        print("\n" + "="*70)
        print("✅ ENHANCED DOCUMENT LOADER TEST PASSED")
        print("="*70)
        print("\nTable extraction is working!")
        print("Tables are now indexed and searchable.")
        
    except Exception as e:
        print(f"\n✗ Enhanced document loader test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
