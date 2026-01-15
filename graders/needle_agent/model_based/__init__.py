"""
Needle Agent - Model-Based Evaluation
======================================
LLM-as-judge evaluation of Needle Agent factual retrieval quality.

Files:
------
- needle_model_based_queries.json: 15 test queries (8 reused + 7 new)
- needle_model_based_grader.py: Model-based grader implementation
- needle_model_based_run_test.py: Standalone test runner

Evaluation Criteria:
-------------------
1. Factual Accuracy (0-1)
2. Completeness (0-1)
3. Precision (0-1)

Judge Model: gpt-4o
Pass Threshold: 0.6 (60%)

Usage:
------
    python graders/needle_agent/model_based/needle_model_based_run_test.py
"""

from pathlib import Path

__version__ = "1.0.0"
__evaluation_type__ = "model_based"
__queries_count__ = 15
__judge_model__ = "gpt-4o"
__pass_threshold__ = 0.6

# Package directory
PACKAGE_DIR = Path(__file__).parent
QUERIES_FILE = PACKAGE_DIR / "needle_model_based_queries.json"
