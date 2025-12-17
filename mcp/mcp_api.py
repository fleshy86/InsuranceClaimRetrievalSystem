"""
MCP Memory API Server
=====================
Simple Flask API that wraps around local file storage for MCP memory operations.

This provides an HTTP interface to memory operations while keeping storage local.

Endpoints:
----------
POST /api/memory/store     - Store a memory
GET  /api/memory/retrieve  - Retrieve memories
DELETE /api/memory/delete  - Delete memories
GET  /api/memory/search    - Search memories

Usage:
------
python mcp_api.py

Then access at: http://localhost:5000
"""

from flask import Flask, request, jsonify
import os
import json
from datetime import datetime
from typing import Dict, List, Optional

app = Flask(__name__)

# Configuration
MEMORY_FILE = "./.memory/entities.json"
MEMORY_DIR = os.path.dirname(MEMORY_FILE)


def init_storage():
    """Initialize memory storage directory and file."""
    if MEMORY_DIR:
        os.makedirs(MEMORY_DIR, exist_ok=True)
    
    if not os.path.exists(MEMORY_FILE):
        initial_data = {"entities": []}
        with open(MEMORY_FILE, 'w') as f:
            json.dump(initial_data, f, indent=2)


def load_memory() -> Dict:
    """Load memory from file."""
    try:
        with open(MEMORY_FILE, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"entities": []}


def save_memory(data: Dict):
    """Save memory to file."""
    with open(MEMORY_FILE, 'w') as f:
        json.dump(data, f, indent=2)


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "MCP Memory API",
        "version": "1.0.0"
    })


@app.route('/api/memory/store', methods=['POST'])
def store_memory():
    """
    Store a memory/observation about an entity.
    
    Request body:
    {
        "entity_name": "claim_CLM-2024-089453",
        "observation": "Marked as high-priority"
    }
    """
    data = request.get_json()
    
    if not data or 'entity_name' not in data or 'observation' not in data:
        return jsonify({
            "status": "error",
            "message": "Missing entity_name or observation"
        }), 400
    
    entity_name = data['entity_name']
    observation = data['observation']
    
    # Load current memory
    memory = load_memory()
    
    # Find or create entity
    entity = None
    for e in memory["entities"]:
        if e["name"] == entity_name:
            entity = e
            break
    
    if entity is None:
        entity = {
            "name": entity_name,
            "observations": []
        }
        memory["entities"].append(entity)
    
    # Add observation with timestamp
    timestamped_obs = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {observation}"
    entity["observations"].append(timestamped_obs)
    
    # Save updated memory
    save_memory(memory)
    
    return jsonify({
        "status": "success",
        "message": f"Stored memory for {entity_name}",
        "entity": entity_name,
        "observation": observation
    })


@app.route('/api/memory/retrieve', methods=['GET'])
def retrieve_memory():
    """
    Retrieve memories.
    
    Query params:
    - entity_name (optional): Specific entity to retrieve
    
    Example: GET /api/memory/retrieve?entity_name=claim_CLM-2024-089453
    """
    entity_name = request.args.get('entity_name')
    
    # Load memory
    memory = load_memory()
    
    if entity_name:
        # Find specific entity
        for entity in memory["entities"]:
            if entity["name"] == entity_name:
                return jsonify({
                    "status": "success",
                    "entity": entity_name,
                    "observations": entity["observations"],
                    "count": len(entity["observations"])
                })
        
        return jsonify({
            "status": "not_found",
            "entity": entity_name,
            "observations": [],
            "count": 0
        })
    else:
        # Return all entities
        return jsonify({
            "status": "success",
            "entities": memory["entities"],
            "count": len(memory["entities"])
        })


@app.route('/api/memory/delete', methods=['DELETE'])
def delete_memory():
    """
    Delete all memories for an entity.
    
    Request body:
    {
        "entity_name": "claim_CLM-2024-089453"
    }
    """
    data = request.get_json()
    
    if not data or 'entity_name' not in data:
        return jsonify({
            "status": "error",
            "message": "Missing entity_name"
        }), 400
    
    entity_name = data['entity_name']
    
    memory = load_memory()
    
    # Filter out the entity
    original_count = len(memory["entities"])
    memory["entities"] = [e for e in memory["entities"] if e["name"] != entity_name]
    
    if len(memory["entities"]) < original_count:
        save_memory(memory)
        return jsonify({
            "status": "success",
            "message": f"Deleted memories for {entity_name}"
        })
    else:
        return jsonify({
            "status": "not_found",
            "message": f"No memories found for {entity_name}"
        })


@app.route('/api/memory/search', methods=['GET'])
def search_memories():
    """
    Search for memories containing a keyword.
    
    Query params:
    - keyword: Keyword to search for
    
    Example: GET /api/memory/search?keyword=deductible
    """
    keyword = request.args.get('keyword')
    
    if not keyword:
        return jsonify({
            "status": "error",
            "message": "Missing keyword parameter"
        }), 400
    
    memory = load_memory()
    matches = []
    
    for entity in memory["entities"]:
        matching_obs = [
            obs for obs in entity["observations"]
            if keyword.lower() in obs.lower()
        ]
        if matching_obs:
            matches.append({
                "entity": entity["name"],
                "observations": matching_obs
            })
    
    return jsonify({
        "status": "success",
        "keyword": keyword,
        "matches": matches,
        "count": len(matches)
    })


if __name__ == '__main__':
    print("="*70)
    print("MCP MEMORY API SERVER")
    print("="*70)
    print("Initializing storage...")
    init_storage()
    print(f"[OK] Memory file: {MEMORY_FILE}")
    print()
    print("Starting server on http://localhost:5000")
    print("="*70)
    print()
    print("Endpoints:")
    print("  GET  /api/health")
    print("  POST /api/memory/store")
    print("  GET  /api/memory/retrieve")
    print("  DELETE /api/memory/delete")
    print("  GET  /api/memory/search")
    print()
    print("Press Ctrl+C to stop")
    print("="*70)
    
    app.run(debug=False, host='0.0.0.0', port=5000)
