"""
Manager Agent - Human Evaluation
=================================
Manual evaluation of Manager Agent routing decisions by domain expert.

Files:
------
- manager_human_queries.json: 5 test queries (3 reused + 2 new)
- manager_human_rubric.md: Scoring guide (1-5 scale per criterion)
- manager_human_evaluation_form.md: Template for recording scores
- manager_human_results_template.json: JSON format for results
- run_human_evaluation_helper.py: Helper script to generate responses

Evaluation Criteria:
-------------------
1. Routing Decision Correctness (1-5)
2. Reasoning Clarity (1-5)
3. Confidence Appropriateness (1-5)
4. Overall Quality (1-5)

Pass Threshold: Average score ≥ 3.0 (60%)

Usage:
------
    python graders/manager_agent/human/run_human_evaluation_helper.py
    
Then manually score using the evaluation form and rubric.
"""

from pathlib import Path

__version__ = "1.0.0"
__evaluation_type__ = "human"
__queries_count__ = 5
__pass_threshold__ = 3.0

# Package directory
PACKAGE_DIR = Path(__file__).parent
QUERIES_FILE = PACKAGE_DIR / "manager_human_queries.json"
RUBRIC_FILE = PACKAGE_DIR / "manager_human_rubric.md"
FORM_FILE = PACKAGE_DIR / "manager_human_evaluation_form.md"
