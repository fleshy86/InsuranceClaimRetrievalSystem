"""
Graders Package
===============
Contains evaluation graders for testing agents in the Insurance Claim Retrieval System.

Grader Types:
-------------
1. Code-Based Graders: Deterministic rule-based evaluation
2. Model-Based Graders: LLM-as-judge evaluation
3. Human Graders: Manual evaluation templates

Agents:
-------
- Manager Agent: Routing accuracy evaluation
- Needle Agent: Factual precision evaluation
- Summary Agent: Completeness evaluation

Usage:
------
Standalone:
    python graders/manager_agent/run_manager_code_based_test.py

As Module (future):
    from graders.manager_agent import ManagerCodeBasedGrader
    grader = ManagerCodeBasedGrader(queries_file)
    results = grader.run_evaluation(get_response_func)
"""

__version__ = "1.0.0"
