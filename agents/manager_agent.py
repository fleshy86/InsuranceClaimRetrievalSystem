"""
Manager Agent (Router)
======================
Routes user queries to the appropriate specialized agent based on query type.

Routing Logic:
--------------
The manager agent analyzes the user's query and determines:
1. MEMORY query: User wants to save/retrieve notes
   → Uses Memory MCP tool directly
   
2. SUMMARY query: High-level overview, timeline, general questions
   → Routes to Summary Agent (uses summary index)
   
3. NEEDLE query: Specific facts, precise details, buried information
   → Routes to Needle Agent (uses hierarchical index)

MCP Integration:
----------------
Manager has access to Memory MCP tool for storing and retrieving user notes,
preferences, and claim annotations. This demonstrates external tool usage.

Classification Method:
---------------------
Uses LLM to classify query type based on:
- Query intent (memory vs overview vs specific detail)
- Question words (remember, save vs summarize vs exact)
- Context clues

Design Decisions:
-----------------
- LLM-based classification (more accurate than keyword matching)
- Clear prompt with examples for consistent routing
- Memory operations handled by manager (sub-agents focus on indexing)
- Returns structured decision with reasoning
"""

import os
from typing import Dict, Literal, Optional
from llama_index.llms.openai import OpenAI
from dotenv import load_dotenv

QueryType = Literal["memory", "summary", "needle"]


class ManagerAgent:
    """
    Router agent that classifies queries and delegates to specialized agents or tools.
    """
    
    def __init__(self, model: str = "gpt-4o-mini", memory_client=None):
        """
        Initialize the manager agent.
        
        Args:
            model: LLM model to use for query classification
            memory_client: Optional MemoryMCPClient instance
        """
        self.model = model
        self.llm = OpenAI(model=model, temperature=0)
        self.memory_client = memory_client
        
        print(f"✓ ManagerAgent initialized")
        print(f"  Model: {model}")
        print(f"  Memory MCP: {'Enabled' if memory_client else 'Disabled'}")
    
    def is_memory_query(self, query: str) -> bool:
        """
        Quick check if query is a memory operation.
        
        Args:
            query: User's question
            
        Returns:
            True if memory query, False otherwise
        """
        query_lower = query.lower()
        
        # Memory operation keywords
        memory_keywords = [
            "remember", "save", "mark", "note", "tag",
            "what did i save", "what did i mark", "my notes",
            "recall what", "show my", "list my",
            "delete", "clear", "remove", "forget"  # Added delete operations
        ]
        
        return any(keyword in query_lower for keyword in memory_keywords)
    
    def classify_query(self, query: str) -> Dict[str, any]:
        """
        Classify the query type using LLM.
        
        Args:
            query: User's question
            
        Returns:
            Dictionary with:
            - query_type: "memory", "summary", or "needle"
            - reasoning: Explanation of classification
            - confidence: High/Medium/Low
        """
        # Quick check for memory queries first
        if self.is_memory_query(query):
            return {
                "query_type": "memory",
                "reasoning": "Query contains memory operation keywords (remember, save, mark, etc.)",
                "confidence": "High"
            }
        
        # Use LLM for summary vs needle classification
        classification_prompt = f"""You are a query classifier for an insurance claim retrieval system.
Your job is to determine if a query is asking for:

1. SUMMARY: High-level overview, timeline, general information, explanations, outcomes, narratives
   Examples:
   - "Summarize this insurance claim"
   - "What was the timeline of events?"
   - "Explain the claim process"
   - "What was the outcome?"
   - "What was the final result?"
   - "Who were the main parties involved?"
   - "Explain what led to the claim"
   - "How was the claim handled?"
   - "Tell me about the major events"
   - "Give me an overview"

2. NEEDLE: Specific factual details, precise information, exact values, buried details
   Examples:
   - "What was the exact odometer reading?"
   - "What paint code was used?"
   - "What is the witness's address?"
   - "What was the patient's blood pressure?"
   - "How much did medical treatment cost exactly?"
   - "What date did repairs begin?"
   - "What was the subrogation recovery amount?"

CLASSIFICATION RULES:
- Keywords indicating SUMMARY: "outcome", "timeline", "parties", "explain", "overview", "how was", "what happened", "describe", "tell me about", "led to", "handled", "process"
- Keywords indicating NEEDLE: "exact", "specific", "what was the", "how much", "how many", "what date", "what time", "address", "code", "number"
- "What was the [outcome/result/final/resolution]" → SUMMARY
- "What was the [exact/specific value/number]" → NEEDLE
- If asking about WHO (parties, people involved) → SUMMARY
- If asking about WHAT (specific detail) → NEEDLE
- Default: If truly ambiguous → SUMMARY (better for overview questions)

User Query: "{query}"

Classify this query as either "summary" or "needle".

Respond in this exact format:
CLASSIFICATION: [summary or needle]
REASONING: [Brief explanation of why]
CONFIDENCE: [High/Medium/Low]"""

        # Get LLM classification
        response = self.llm.complete(classification_prompt)
        response_text = response.text.strip()
        
        # Parse response
        classification = self._parse_classification(response_text)
        
        return classification
    
    def handle_memory(self, query: str) -> str:
        """
        Handle memory operations (store, retrieve, or delete).
        
        Args:
            query: Memory-related query
            
        Returns:
            Response message
        """
        if not self.memory_client:
            return "Memory functionality is not enabled."
        
        print(f"\n{'='*70}")
        print(f"MANAGER AGENT - MEMORY OPERATION")
        print(f"{'='*70}")
        print(f"Query: '{query}'")
        
        query_lower = query.lower()
        
		# Check for delete keywords first
        if any(kw in query_lower for kw in ["delete", "clear", "remove", "forget"]):
            # Use LLM to verify intent
            intent_prompt = f"""Is the user asking to DELETE previously saved notes/memories?
Answer YES only if they explicitly want to delete/clear/remove saved information.
Answer NO if they're just using casual language like "forget it" or "never mind".

User Query: "{query}"

Answer (YES or NO):"""
        
            response = self.llm.complete(intent_prompt)
            is_delete = "YES" in response.text.upper()
        else:
            is_delete = False
        if is_delete:
            # DELETE operation
            result = self.memory_client.delete_memory("claim_CLM-2024-089453")
            if result["status"] == "success":
                answer = "✓ All saved notes have been deleted."
            else:
                answer = "No saved notes found to delete."
        # Determine store\retrieve operation type
        is_store = any(kw in query_lower for kw in ["remember", "save", "mark", "note", "tag"])
        is_retrieve = any(kw in query_lower for kw in ["what did i", "show my", "list my", "recall"])

        if is_store and not is_retrieve:
            # STORE operation
            # Use LLM to extract what to remember
            extract_prompt = f"""Extract what the user wants to remember from this query.
Return ONLY the observation to store, nothing else.

Query: "{query}"

Observation to store:"""
            
            response = self.llm.complete(extract_prompt)
            observation = response.text.strip()
            
            # Store in memory (using default entity name)
            result = self.memory_client.store_memory(
                "claim_CLM-2024-089453",  # Could extract from context
                observation
            )
            
            answer = f"✓ Noted! I've saved: '{observation}'"
            
        elif is_retrieve:
            # RETRIEVE operation
            result = self.memory_client.retrieve_memory("claim_CLM-2024-089453")
            
            if result["status"] == "success" and result["count"] > 0:
                observations = result["observations"]
                answer = f"Here are your saved notes ({result['count']}):\n\n"
                for i, obs in enumerate(observations, 1):
                    answer += f"{i}. {obs}\n"
            else:
                answer = "I don't have any saved notes for this claim yet."
        
        else:
            # Unclear operation or conflicting keywords
            answer = "I'm not sure what memory operation you want. Could you clarify if you want to save, retrieve, or delete information?"
        
        print(f"\n✓ Memory operation completed")
        print(f"{'='*70}\n")
        
        return answer
    
    def _parse_classification(self, response_text: str) -> Dict[str, any]:
        """
        Parse the LLM's classification response.
        
        Args:
            response_text: Raw LLM response
            
        Returns:
            Structured classification dictionary
        """
        lines = response_text.split('\n')
        
        query_type = "needle"  # Default
        reasoning = "Unable to parse reasoning"
        confidence = "Medium"
        
        for line in lines:
            line = line.strip()
            
            if line.startswith("CLASSIFICATION:"):
                classification_str = line.split(":", 1)[1].strip().lower()
                if "summary" in classification_str:
                    query_type = "summary"
                elif "needle" in classification_str:
                    query_type = "needle"
            
            elif line.startswith("REASONING:"):
                reasoning = line.split(":", 1)[1].strip()
            
            elif line.startswith("CONFIDENCE:"):
                confidence = line.split(":", 1)[1].strip()
        
        return {
            "query_type": query_type,
            "reasoning": reasoning,
            "confidence": confidence
        }
    
    def route_query(
        self, 
        query: str,
        summary_agent=None,
        needle_agent=None
    ) -> Dict[str, any]:
        """
        Complete routing pipeline: classify query and delegate appropriately.
        
        Handles three query types:
        1. MEMORY: Store/retrieve user notes → Use Memory MCP
        2. SUMMARY: Overview queries → Route to Summary Agent
        3. NEEDLE: Specific details → Route to Needle Agent
        
        Args:
            query: User's question
            summary_agent: Instance of SummaryAgent (optional)
            needle_agent: Instance of NeedleAgent (optional)
            
        Returns:
            Dictionary with:
            - query: Original query
            - query_type: Classification result
            - agent_used: Which agent/tool handled it
            - answer: Response
            - reasoning: Classification reasoning
        """
        print(f"\n{'='*70}")
        print(f"MANAGER AGENT - QUERY ROUTING")
        print(f"{'='*70}")
        print(f"Query: '{query}'")
        
        # Step 1: Classify query
        classification = self.classify_query(query)
        query_type = classification["query_type"]
        
        print(f"\n📊 Classification Result:")
        print(f"  Type: {query_type.upper()}")
        print(f"  Reasoning: {classification['reasoning']}")
        print(f"  Confidence: {classification['confidence']}")
        
        # Step 2: Route based on type
        if query_type == "memory":
            print(f"\n🔀 Routing to → MEMORY MCP TOOL")
            agent_used = "MemoryMCP"
            answer = self.handle_memory(query)
            
        elif query_type == "summary":
            print(f"\n🔀 Routing to → SUMMARY AGENT")
            if summary_agent is None:
                answer = "Summary agent is not available."
                agent_used = "None"
            else:
                agent_used = "SummaryAgent"
                answer = summary_agent.answer(query)
                
        else:  # needle
            print(f"\n🔀 Routing to → NEEDLE AGENT")
            if needle_agent is None:
                answer = "Needle agent is not available."
                agent_used = "None"
            else:
                agent_used = "NeedleAgent"
                answer = needle_agent.answer(query)
        
        # Step 3: Return complete result
        result = {
            "query": query,
            "query_type": query_type,
            "agent_used": agent_used,
            "answer": answer,
            "classification_reasoning": classification["reasoning"],
            "confidence": classification["confidence"]
        }
        
        print(f"\n✓ Query processed successfully")
        print(f"{'='*70}\n")
        
        return result
    
    def explain_routing(self, query: str) -> str:
        """
        Explain how a query would be routed (without actually routing).
        Useful for debugging and understanding the system.
        
        Args:
            query: User's question
            
        Returns:
            Explanation string
        """
        classification = self.classify_query(query)
        
        explanation = f"""
Query: "{query}"

Classification: {classification['query_type'].upper()}
Reasoning: {classification['reasoning']}
Confidence: {classification['confidence']}

This query would be routed to: {classification['query_type'].upper()} AGENT

How the agent would handle it:
"""
        
        if classification['query_type'] == "summary":
            explanation += """
- Uses the Summary Index (pre-computed summaries)
- Retrieves document-level overview and timeline
- Generates high-level answer about the claim
- Fast response (no need to search all chunks)
"""
        else:
            explanation += """
- Uses the Hierarchical Index (chunked document)
- Performs vector similarity search on small chunks
- Auto-merges chunks if more context needed
- Finds specific factual details buried in document
"""
        
        return explanation


# Example usage and testing
if __name__ == "__main__":

    import sys
    import os
    # Add project root to Python path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    """
    Test the manager agent's classification logic.
    """
    print("="*70)
    print("TESTING MANAGER AGENT (CLASSIFICATION)")
    print("="*70)

    load_dotenv() # Load API key from .env file

    print(f"✓ API key configured\n")
    
    try:
        from mcp.mcp_tools import MemoryMCPClient
        memory = MemoryMCPClient()
        print("✓ Memory MCP loaded successfully")
    except Exception as e:
        memory = None
        print(f"⚠️  MCP not available: {e}")

    try:
        # Initialize manager agent
        manager = ManagerAgent(model="gpt-4o-mini", memory_client=memory)
        
        # Test queries
        test_queries = [
            # Cluade tests
            # Summary queries
            #"Summarize this insurance claim",
            #"What was the timeline of events?",
            #"Give me an overview of the claim outcome",
            #
            ## Needle queries
            #"What was the exact odometer reading?",
            #"What paint code was used for repairs?",
            #"What is the witness David Thompson's address?",
            #"What was the patient's resting heart rate?",
            #
            ## Edge cases
            #"How much did everything cost?",  # Could be either
            #"When did the accident happen?"  # Could be either
            
            # My tests
            #"Who was the claim adjuster from 11/12/2024?", # Needle
            #"Summarize the sequence of events that led to the denial of claim #2024-887B.", # Summary
            #"What was the total repair cost approved for claim #2025-4521?", # Needle
            #"What are the main reasons for the delay in processing the liability claim filed by the third party?", # Summary
            #"List the exact date and amount of the final settlement payment made.", # Needle
            #"Does the collision report mention pre-existing damage to the rear bumper?", # Needle            
            #"Outline the key disagreements between the two appraisal reports regarding the fire damage assessment.", # Summary
            #"Give me a chronological summary of all communication (emails, calls, and letters) with the policyholder regarding their claim, starting from the date of loss.", # Summary
            #"Provide the VIN (Vehicle Identification Number) associated with the loss vehicle in claim #C-901-XZ.", # Needle
            #"Provide a brief overview of the medical treatments and associated costs for the worker's compensation claim over the past 6 months.", # Summary
            #"What is the status of the deductible payment, and if it has been received, what is the next step in the claims process?", # Edge
            #"List all outstanding documents required for the claim. Then, for the most critical missing document, explain why it is delaying the claim closure.", # Edge

            # MEMORY queries (for MCP tool)
            #"Remember this claim as high-priority",
            #"Mark this claim as non-issue",
            #"What did I save about this claim?",
            #"Retrieve my saved claim, if exist.",
            #"Mark this for follow-up on deductible",
            #"Show me my saved notes"
            
            # MEMORY DELETE operations
            #"Delete all my saved notes for this claim",
            #"Clear all my memories about this claim",
            #"Remove all my saved notes",
            #"Forget everything I told you about this claim",

            # EDGE CASES (should NOT trigger deletion)
            #"What was the odometer reading, forget?",
            #"Never mind, forget I asked",
            #"I can't remember, forget about it",
        ]
        
        print("\n" + "="*70)
        print("CLASSIFICATION TESTS")
        print("="*70)
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n[Test {i}/{len(test_queries)}]")
            print(f"Query: '{query}'")
            
            classification = manager.classify_query(query)
            
            print(f"  → Type: {classification['query_type'].upper()}")
            print(f"  → Reasoning: {classification['reasoning']}")
            print(f"  → Confidence: {classification['confidence']}")
        
            # Test full routing (with MCP integration)
            if classification['query_type'] == "memory":
                print("\n" + "="*70)
                print("TESTING FULL ROUTING WITH MEMORY MCP")
                print("="*70)            
                print(f"\n{'='*70}")
                result = manager.route_query(query)
                print(f"\nQuery: '{query}'")
                print(f"Type: {result['query_type'].upper()}")
                print(f"Agent: {result['agent_used']}")
                print(f"Answer: {result['answer']}")

        # Test explanation feature
        print("\n" + "="*70)
        print("TESTING EXPLANATION FEATURE")
        print("="*70)
        
        sample_query = "What was the exact odometer reading?"
        explanation = manager.explain_routing(sample_query)
        print(explanation)
        
        print("\n" + "="*70)
        print("✅ MANAGER AGENT TEST PASSED")
        print("="*70)
        print("\nThe manager agent successfully classifies queries!")
        print("Next step: Implement SummaryAgent and NeedleAgent")
        
    except Exception as e:
        print(f"\n✗ Manager agent test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
