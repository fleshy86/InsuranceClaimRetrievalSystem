"""
Needle Agent - Code-Based Evaluation
=====================================
Deterministic evaluation of Needle Agent factual retrieval accuracy.

Files:
------
- needle_code_based_queries.json: 20 test queries (8 reused + 12 new)
- needle_code_based_grader.py: Code-based grader implementation
- needle_code_based_run_test.py: Standalone test runner

Evaluation Method:
------------------
Checks if the answer contains the expected factual value using flexible string matching.

Usage:
------
    python graders/needle_agent/code_based/needle_code_based_run_test.py
"""

from pathlib import Path

__version__ = "1.0.0"
__evaluation_type__ = "code_based"
__queries_count__ = 20

# Package directory
PACKAGE_DIR = Path(__file__).parent
QUERIES_FILE = PACKAGE_DIR / "needle_code_based_queries.json"
