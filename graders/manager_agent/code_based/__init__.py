"""
Manager Agent - Code-Based Evaluation
======================================
Deterministic rule-based evaluation of Manager Agent routing decisions.

Files:
------
- manager_code_based_queries.json: 20 test queries
- manager_code_based_grader.py: Code-based grader implementation
- manager_code_based_run_test.py: Standalone test runner

Usage:
------
    python graders/manager_agent/code_based/manager_code_based_run_test.py
"""

from pathlib import Path

__version__ = "1.0.0"
__evaluation_type__ = "code_based"
__queries_count__ = 20

# Package directory
PACKAGE_DIR = Path(__file__).parent
QUERIES_FILE = PACKAGE_DIR / "manager_code_based_queries.json"
