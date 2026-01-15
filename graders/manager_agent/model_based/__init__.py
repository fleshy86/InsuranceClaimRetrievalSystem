"""
Manager Agent - Model-Based Evaluation
=======================================
LLM-as-judge evaluation of Manager Agent routing quality.

Files:
------
- model_based_queries.json: 15 test queries (randomized order)
- model_based_grader.py: Model-based grader implementation
- model_based_run_test.py: Standalone test runner

Evaluation Criteria:
-------------------
1. Routing Correctness (0-1)
2. Reasoning Quality (0-1)
3. Confidence Appropriateness (0-1)

Judge Model: gpt-4o
Pass Threshold: 0.6 (60%)

Usage:
------
    python graders/manager_agent/model_based/manager_model_based_run_test.py
"""

from pathlib import Path

__version__ = "1.0.0"
__evaluation_type__ = "model_based"
__queries_count__ = 15
__judge_model__ = "gpt-4o"
__pass_threshold__ = 0.6

# Package directory
PACKAGE_DIR = Path(__file__).parent
QUERIES_FILE = PACKAGE_DIR / "manager_model_based_queries.json"
