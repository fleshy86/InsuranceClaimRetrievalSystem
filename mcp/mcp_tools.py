"""
MCP Tools Integration
=====================
Integrates Model Context Protocol (MCP) tools with the insurance claim agents.

This module provides integration with Memory MCP server via external API,
allowing agents to:
- Store information for later retrieval (notes, priorities, preferences)
- Recall previously stored information across sessions
- Maintain persistent context

Memory MCP Architecture:
------------------------
- API Server (mcp_api.py): Flask REST API handling requests
- Storage: Local files in .memory/entities.json
- Client (this file): HTTP requests to API
- Auto-start: API server starts automatically if not running

Use Cases:
----------
1. Mark claims with tags (high-priority, follow-up needed, etc.)
2. Save user notes about claims
3. Remember user preferences
4. Track conversation context across sessions

Example Queries:
----------------
- "Remember this claim as high-priority"
- "Mark this claim for follow-up on the deductible"
- "What claims did I mark as urgent?"
- "Show me my saved notes"
"""

import os
import subprocess
import time
import atexit
import requests
from typing import Dict, List, Optional


class MemoryMCPClient:
    """
    Client for interacting with Memory MCP API server.
    
    This version uses HTTP requests to communicate with the API server,
    which handles local file storage. The API server is automatically
    started if not already running.
    """
    
    _api_process = None  # Class variable to track subprocess
    
    def __init__(self, api_url: str = "http://localhost:5000"):
        """
        Initialize Memory MCP client and auto-start API if needed.
        
        Args:
            api_url: Base URL of the MCP API server
        """
        self.api_url = api_url
        
        # Check if API is already running
        if not self._check_api_health():
            print("⚙️  API server not running, starting it...")
            self._start_api_server()
            
            # Wait for server to start (max 15 seconds - Flask subprocess is slower)
            print("  Waiting for API server", end="", flush=True)
            for i in range(30):
                print(".", end="", flush=True)
                time.sleep(0.5)
                if self._check_api_health():
                    print(" ✓")
                    break
            else:
                print(" ✗")
                # Check if process is still running
                if MemoryMCPClient._api_process:
                    is_alive = MemoryMCPClient._api_process.poll() is None
                    print(f"  Process status: {'Running' if is_alive else 'Died'}")
                print("  ⚠️  API server took too long to start")
                print("  Try running manually: python mcp/mcp_api.py")
                raise RuntimeError("API server startup timeout. Flask may need more time in subprocess mode.")
        
        print(f"✓ MemoryMCPClient initialized")
        print(f"  API server: {self.api_url}")
    
    def _check_api_health(self) -> bool:
        """Check if API server is running and healthy."""
        try:
            response = requests.get(f"{self.api_url}/api/health", timeout=2)
            return response.status_code == 200
        except:
            return False
    
    def _start_api_server(self):
        """Start API server as background process."""
        import sys
        
        # Path to mcp_api.py (same directory as this file)
        api_script = os.path.join(os.path.dirname(__file__), "mcp_api.py")
        
        if not os.path.exists(api_script):
            raise FileNotFoundError(f"API script not found: {api_script}")
        
        # Start as subprocess (capture output for debugging)
        import tempfile
        stderr_file = tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='_api_error.log')
        
        MemoryMCPClient._api_process = subprocess.Popen(
            [sys.executable, api_script],
            stdout=subprocess.DEVNULL,
            stderr=stderr_file,
            start_new_session=True  # Detach from parent process
        )
        
        # Register cleanup on exit
        atexit.register(self._stop_api_server)
        
        print(f"  Started API server (PID: {MemoryMCPClient._api_process.pid})")
    
    @classmethod
    def _stop_api_server(cls):
        """Stop API server on exit."""
        if cls._api_process:
            try:
                cls._api_process.terminate()
                cls._api_process.wait(timeout=5)
                print("\n✓ API server stopped")
            except:
                pass  # Server already stopped
    
    def store_memory(self, entity_name: str, observation: str) -> Dict[str, str]:
        """
        Store a memory/observation about an entity.
        
        Args:
            entity_name: Name/ID of the entity (e.g., "claim_CLM-2024-089453")
            observation: What to remember about this entity
            
        Returns:
            Result dictionary with status
        """
        print(f"\n🧠 Storing memory via API...")
        print(f"  Entity: {entity_name}")
        print(f"  Observation: {observation}")
        
        try:
            response = requests.post(
                f"{self.api_url}/api/memory/store",
                json={
                    "entity_name": entity_name,
                    "observation": observation
                },
                timeout=5
            )
            
            result = response.json()
            
            if response.status_code == 200:
                print(f"  ✓ Memory stored")
            else:
                print(f"  ✗ Failed: {result.get('message')}")
            
            return result
            
        except requests.exceptions.RequestException as e:
            print(f"  ✗ API request failed: {e}")
            return {
                "status": "error",
                "message": f"API connection failed: {str(e)}"
            }
    
    def retrieve_memory(self, entity_name: Optional[str] = None) -> Dict[str, any]:
        """
        Retrieve memories.
        
        Args:
            entity_name: Specific entity to retrieve (None = all entities)
            
        Returns:
            Dictionary with retrieved memories
        """
        print(f"\n🔍 Retrieving memory via API...")
        if entity_name:
            print(f"  Entity: {entity_name}")
        else:
            print(f"  Retrieving all entities")
        
        try:
            params = {"entity_name": entity_name} if entity_name else {}
            response = requests.get(
                f"{self.api_url}/api/memory/retrieve",
                params=params,
                timeout=5
            )
            
            result = response.json()
            
            if response.status_code == 200:
                if entity_name:
                    count = result.get('count', 0)
                    print(f"  ✓ Found {count} observation(s)")
                else:
                    count = result.get('count', 0)
                    print(f"  ✓ Found {count} entity/entities")
            else:
                print(f"  ⚠️  {result.get('message', 'Unknown error')}")
            
            return result
            
        except requests.exceptions.RequestException as e:
            print(f"  ✗ API request failed: {e}")
            return {
                "status": "error",
                "message": f"API connection failed: {str(e)}"
            }
    
    def delete_memory(self, entity_name: str) -> Dict[str, str]:
        """
        Delete all memories for an entity.
        
        Args:
            entity_name: Entity to delete
            
        Returns:
            Result dictionary
        """
        print(f"\n🗑️  Deleting memory via API: {entity_name}")
        
        try:
            response = requests.delete(
                f"{self.api_url}/api/memory/delete",
                json={"entity_name": entity_name},
                timeout=5
            )
            
            result = response.json()
            
            if response.status_code == 200:
                print(f"  ✓ Deleted")
            else:
                print(f"  ⚠️  {result.get('message')}")
            
            return result
            
        except requests.exceptions.RequestException as e:
            print(f"  ✗ API request failed: {e}")
            return {
                "status": "error",
                "message": f"API connection failed: {str(e)}"
            }
    
    def search_memories(self, keyword: str) -> Dict[str, any]:
        """
        Search for memories containing a keyword.
        
        Args:
            keyword: Keyword to search for
            
        Returns:
            Matching memories
        """
        print(f"\n🔎 Searching memories via API for: '{keyword}'")
        
        try:
            response = requests.get(
                f"{self.api_url}/api/memory/search",
                params={"keyword": keyword},
                timeout=5
            )
            
            result = response.json()
            
            if response.status_code == 200:
                count = result.get('count', 0)
                print(f"  ✓ Found {count} matching entity/entities")
            else:
                print(f"  ⚠️  {result.get('message', 'Unknown error')}")
            
            return result
            
        except requests.exceptions.RequestException as e:
            print(f"  ✗ API request failed: {e}")
            return {
                "status": "error",
                "message": f"API connection failed: {str(e)}"
            }


# Example usage and testing
if __name__ == "__main__":
    """
    Test the Memory MCP client.
    """
    print("="*70)
    print("TESTING MEMORY MCP CLIENT (with API)")
    print("="*70)
    
    try:
        # Initialize client (will auto-start API)
        client = MemoryMCPClient()
        
        # Test 1: Store memories
        print("\n" + "="*70)
        print("TEST 1: STORING MEMORIES")
        print("="*70)
        
        result1 = client.store_memory(
            "claim_CLM-2024-089453",
            "Marked as high-priority for review"
        )
        print(f"\nResult: {result1['message']}")
        
        result2 = client.store_memory(
            "claim_CLM-2024-089453",
            "Follow-up needed: verify deductible refund was received"
        )
        print(f"\nResult: {result2['message']}")
        
        result3 = client.store_memory(
            "user_preferences",
            "Prefers detailed explanations over brief summaries"
        )
        print(f"\nResult: {result3['message']}")
        
        # Test 2: Retrieve specific entity
        print("\n" + "="*70)
        print("TEST 2: RETRIEVING SPECIFIC ENTITY")
        print("="*70)
        
        result = client.retrieve_memory("claim_CLM-2024-089453")
        if result["status"] == "success":
            print(f"\nEntity: {result['entity']}")
            print(f"Observations ({result['count']}):")
            for i, obs in enumerate(result["observations"], 1):
                print(f"  {i}. {obs}")
        
        # Test 3: Retrieve all entities
        print("\n" + "="*70)
        print("TEST 3: RETRIEVING ALL ENTITIES")
        print("="*70)
        
        result = client.retrieve_memory()
        if result["status"] == "success":
            print(f"\nTotal entities: {result['count']}")
            for entity in result["entities"]:
                print(f"\n  Entity: {entity['name']}")
                print(f"  Observations: {len(entity['observations'])}")
                for obs in entity["observations"]:
                    print(f"    - {obs}")
        
        # Test 4: Search memories
        print("\n" + "="*70)
        print("TEST 4: SEARCHING MEMORIES")
        print("="*70)
        
        result = client.search_memories("deductible")
        if result["matches"]:
            print(f"\nSearch results for '{result['keyword']}':")
            for match in result["matches"]:
                print(f"\n  Entity: {match['entity']}")
                for obs in match["observations"]:
                    print(f"    - {obs}")
        else:
            print(f"\nNo matches found for '{result['keyword']}'")
        
        # Test 5: Delete memory
        print("\n" + "="*70)
        print("TEST 5: DELETING MEMORY (Optional)")
        print("="*70)
        print("Skipping delete test to preserve memories...")
        # Uncomment to test deletion:
        # result = client.delete_memory("claim_CLM-2024-089453")
        # print(f"\nResult: {result['message']}")
        
        print("\n" + "="*70)
        print("✅ MEMORY MCP CLIENT TEST PASSED")
        print("="*70)
        print("\nMemory MCP integration with API working correctly!")
        print(f"API server: {client.api_url}")
        print("Storage: .memory/entities.json (local)")
        print("\nYou can now integrate this with your agents.")
        
    except Exception as e:
        print(f"\n✗ Memory MCP test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
