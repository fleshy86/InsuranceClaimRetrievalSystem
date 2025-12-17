"""
Summary Generator Module
=========================
Generates summaries using MapReduce approach for the summary index.

MapReduce Strategy:
-------------------
MAP Phase:
  - Split document into manageable chunks
  - Summarize each chunk individually (parallel processing conceptually)
  - Create concise 2-3 sentence summaries per chunk

REDUCE Phase:
  - Combine chunk summaries into section-level summaries
  - Create document-level overview summary
  - Generate timeline of key events

Why MapReduce?
- Handles large documents that exceed LLM context limits
- Creates summaries at multiple granularities
- Efficient for hierarchical summarization

Design Decisions:
-----------------
- Chunk size for summarization: ~2000 characters (manageable for LLM)
- Summary style: Factual, focused on dates, amounts, people, events
- LLM model: gpt-4o-mini (cost-effective, good quality)
"""

import os
from typing import List, Dict
from llama_index.core import Document
from llama_index.llms.openai import OpenAI
from dotenv import load_dotenv

class SummaryGenerator:
    """
    Generates multi-level summaries using MapReduce approach.
    """
    
    def __init__(
        self,
        model: str = "gpt-4o-mini",
        chunk_size: int = 2000,
        max_chunks_to_process: int = 10
    ):
        """
        Initialize the summary generator.
        
        Args:
            model: OpenAI model to use for summarization
            chunk_size: Character size for each chunk to summarize
            max_chunks_to_process: Limit chunks for cost control
        """
        self.model = model
        self.chunk_size = chunk_size
        self.max_chunks_to_process = max_chunks_to_process
        
        # Initialize LLM
        self.llm = OpenAI(model=model, temperature=0.1)
        
        print(f"✓ SummaryGenerator initialized")
        print(f"  Model: {model}")
        print(f"  Chunk size: {chunk_size} characters")
        print(f"  Max chunks: {max_chunks_to_process}")
    
    def generate_summaries(
        self, 
        documents: List[Document]
    ) -> Dict[str, any]:
        """
        Generate summaries using MapReduce approach.
        
        Process:
        1. MAP: Split document and summarize each chunk
        2. REDUCE: Combine chunk summaries into document summary
        3. Generate timeline overview
        4. Extract key entities
        
        Args:
            documents: List of documents to summarize
            
        Returns:
            Dictionary containing:
            - chunk_summaries: List of individual chunk summaries
            - document_summary: Overall document summary
            - timeline_overview: Key events timeline
            - key_entities: Important people, amounts, dates
        """
        print(f"\n📝 Generating summaries (MapReduce)...")
        
        # Combine all document text
        full_text = "\n\n".join([doc.text for doc in documents])
        print(f"  Total document length: {len(full_text):,} characters")
        
        # MAP Phase
        chunk_summaries = self._map_phase(full_text)
        
        # REDUCE Phase
        document_summary = self._reduce_phase(chunk_summaries)
        
        # Generate timeline
        timeline_overview = self._generate_timeline(document_summary)
        
        # Extract key entities
        key_entities = self._extract_key_entities(document_summary)
        
        summaries = {
            "chunk_summaries": chunk_summaries,
            "document_summary": document_summary,
            "timeline_overview": timeline_overview,
            "key_entities": key_entities
        }
        
        print(f"✓ Summaries generated successfully")
        print(f"  Chunk summaries: {len(chunk_summaries)}")
        print(f"  Document summary length: {len(document_summary)} chars")
        
        return summaries
    
    def _map_phase(self, text: str) -> List[str]:
        """
        MAP Phase: Summarize each chunk individually.
        
        Args:
            text: Full document text
            
        Returns:
            List of chunk summaries
        """
        print(f"\n  [MAP PHASE] Summarizing individual chunks...")
        
        # Split text into chunks
        chunks = []
        for i in range(0, len(text), self.chunk_size):
            chunk = text[i:i + self.chunk_size]
            chunks.append(chunk)
        
        # Limit chunks for cost control
        chunks = chunks[:self.max_chunks_to_process]
        print(f"    Processing {len(chunks)} chunks")
        
        # Summarize each chunk
        chunk_summaries = []
        for i, chunk in enumerate(chunks, 1):
            prompt = f"""Summarize the following section of an insurance claim document in 2-3 concise sentences.
Focus on:
- Key dates and timestamps
- Important amounts (costs, payments)
- People involved
- Critical events or decisions

Section text:
{chunk}

Summary (2-3 sentences):"""
            
            response = self.llm.complete(prompt)
            summary = response.text.strip()
            chunk_summaries.append(summary)
            
            print(f"      ✓ Chunk {i}/{len(chunks)} summarized")
        
        print(f"    [MAP] Complete: {len(chunk_summaries)} summaries created")
        return chunk_summaries
    
    def _reduce_phase(self, chunk_summaries: List[str]) -> str:
        """
        REDUCE Phase: Combine chunk summaries into document summary.
        
        Args:
            chunk_summaries: List of individual chunk summaries
            
        Returns:
            Combined document-level summary
        """
        print(f"\n  [REDUCE PHASE] Creating document-level summary...")
        
        # Combine all chunk summaries
        combined = "\n\n".join([
            f"Section {i+1}: {summary}" 
            for i, summary in enumerate(chunk_summaries)
        ])
        
        prompt = f"""Given these section summaries from an insurance claim document, create a comprehensive 
document-level summary (4-6 sentences) that captures:

1. The main incident (what happened, when, where)
2. Key parties involved (insured, third party, adjuster)
3. Major timeline events (filing, inspection, repairs, medical treatment)
4. Financial outcome (total amounts, claim status)
5. Final resolution

Section Summaries:
{combined}

Document Summary (4-6 sentences):"""
        
        response = self.llm.complete(prompt)
        document_summary = response.text.strip()
        
        print(f"    [REDUCE] Complete: Document summary created")
        return document_summary
    
    def _generate_timeline(self, document_summary: str) -> str:
        """
        Generate a timeline overview from the document summary.
        
        Args:
            document_summary: Document-level summary
            
        Returns:
            Timeline of key events
        """
        print(f"\n  [TIMELINE] Extracting key events timeline...")
        
        prompt = f"""Based on this insurance claim summary, extract a timeline of key events.
Format as a bulleted list with dates and brief descriptions.

Summary:
{document_summary}

Timeline (bullet points with dates):"""
        
        response = self.llm.complete(prompt)
        timeline = response.text.strip()
        
        print(f"    [TIMELINE] Complete")
        return timeline
    
    def _extract_key_entities(self, document_summary: str) -> Dict[str, List[str]]:
        """
        Extract key entities from the summary.
        
        Args:
            document_summary: Document-level summary
            
        Returns:
            Dictionary of entity types and values
        """
        print(f"\n  [ENTITIES] Extracting key entities...")
        
        prompt = f"""Extract key entities from this insurance claim summary.
Format as JSON with these categories:
- people: Names of people mentioned
- amounts: Financial amounts (with $ symbol)
- dates: Important dates
- locations: Places mentioned
- vehicles: Vehicle information

Summary:
{document_summary}

Return ONLY valid JSON, no additional text:"""
        
        response = self.llm.complete(prompt)
        
        # Try to parse JSON, fallback to empty dict if fails
        try:
            import json
            entities = json.loads(response.text.strip())
        except:
            print(f"    Warning: Could not parse entities JSON")
            entities = {
                "people": [],
                "amounts": [],
                "dates": [],
                "locations": [],
                "vehicles": []
            }
        
        print(f"    [ENTITIES] Complete")
        return entities
    
    def save_summaries(self, summaries: Dict, output_path: str = "../storage/summaries.json"):
        """
        Save summaries to JSON file.
        
        Args:
            summaries: Dictionary of summaries
            output_path: Path to save JSON file
        """
        import json
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(summaries, f, indent=2)
        
        print(f"\n💾 Summaries saved to: {output_path}")
    
    def load_summaries(self, input_path: str = "../storage/summaries.json") -> Dict:
        """
        Load summaries from JSON file.
        
        Args:
            input_path: Path to JSON file
            
        Returns:
            Dictionary of summaries
        """
        import json
        
        with open(input_path, 'r') as f:
            summaries = json.load(f)
        
        print(f"\n📂 Summaries loaded from: {input_path}")
        return summaries


# Example usage and testing
if __name__ == "__main__":
    """
    Test the summary generator.
    """
    print("="*70)
    print("TESTING SUMMARY GENERATOR")
    print("="*70)
    
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    from indexing.document_loader import DocumentLoader

    load_dotenv() # Load API key from .env file

    print(f"✓ API key configured")
    
    try:
        # Step 1: Load document
        print("\n[Step 1/2] Loading document...")
        pdf_path = "../insurance_claim_timeline.pdf"
        loader = DocumentLoader(pdf_path)
        documents = loader.load()
        
        # Step 2: Generate summaries
        print("\n[Step 2/2] Generating summaries...")
        generator = SummaryGenerator(
            model="gpt-4o-mini",
            chunk_size=2000,
            max_chunks_to_process=10  # Limit for testing
        )
        
        summaries = generator.generate_summaries(documents)
        
        # Display results
        print("\n" + "="*70)
        print("SUMMARY RESULTS")
        print("="*70)
        
        print("\n📄 DOCUMENT SUMMARY:")
        print(summaries["document_summary"])
        
        print("\n📅 TIMELINE OVERVIEW:")
        print(summaries["timeline_overview"])
        
        print("\n👥 KEY ENTITIES:")
        import json
        print(json.dumps(summaries["key_entities"], indent=2))
        
        print(f"\n📊 CHUNK SUMMARIES ({len(summaries['chunk_summaries'])} total):")
        for i, chunk_summary in enumerate(summaries["chunk_summaries"][:3], 1):
            print(f"\n  Chunk {i}:")
            print(f"  {chunk_summary}")
        
        if len(summaries["chunk_summaries"]) > 3:
            print(f"\n  ... and {len(summaries['chunk_summaries']) - 3} more chunk summaries")
        
        # Save summaries
        generator.save_summaries(summaries)
        
        print("\n" + "="*70)
        print("✅ SUMMARY GENERATOR TEST PASSED")
        print("="*70)
        
    except Exception as e:
        print(f"\n✗ Summary generator test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
