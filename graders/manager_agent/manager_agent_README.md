# Manager Agent Evaluation

This directory contains evaluation graders for the Manager Agent (routing component).

## Directory Structure

```
manager_agent/
├── README.md                    # This file
├── code_based/                  # Code-based (deterministic) evaluation
│   ├── __init__.py
│   ├── manager_code_based_queries.json      # 20 test queries
│   ├── manager_code_based_grader.py         # Grader implementation
│   ├── manager_code_based_run_test.py       # Test runner
│   └── results/
│       └── results.json                     # Evaluation results
├── model_based/                 # Model-based (LLM-as-judge) evaluation
│   ├── __init__.py
│   ├── manager_model_based_queries.json     # 15 test queries (randomized)
│   ├── manager_model_based_grader.py        # Grader implementation
│   ├── manager_model_based_run_test.py      # Test runner
│   └── results/
│       └── results.json                     # Evaluation results
└── human/                       # Human (manual) evaluation
    ├── __init__.py
    ├── README.md                            # Human evaluation guide
    ├── manager_human_queries.json           # 5 test queries (3 reused + 2 new)
    ├── manager_human_rubric.md              # Scoring guide (1-5 scale)
    ├── manager_human_evaluation_form.md     # Template for recording scores
    ├── manager_human_results_template.json  # JSON format for results
    ├── run_human_evaluation_helper.py       # Helper to generate responses
    └── results/
        └── manager_human_results.json       # Your completed evaluation
```

## Evaluation Types

### 1. Code-Based (Deterministic)

**Purpose:** Test routing accuracy with exact matching

**Queries:** 20 queries
- 8 Needle (40%)
- 8 Summary (40%)
- 4 Memory (20%)
- Consecutive by type

**Check:** `agent_used == expected_agent`

**Output:** Pass/Fail (binary)

**Run:**
```bash
python graders/manager_agent/code_based/manager_code_based_run_test.py
```

**Cost:** Free (no API calls)

**Speed:** Fast (~30 seconds)

**Your Results:** ✅ **100% accuracy (20/20)**

---

### 2. Model-Based (LLM-as-Judge)

**Purpose:** Evaluate routing quality and reasoning

**Queries:** 15 queries
- 6 Needle (40%)
- 6 Summary (40%)
- 3 Memory (20%)
- Randomized order
- Includes 2 edge cases

**Evaluation Criteria (0-1 scale each):**
1. Routing Correctness
2. Reasoning Quality
3. Confidence Appropriateness

**Judge:** gpt-4o

**Pass Threshold:** 0.6 (60%)

**Output:** Score 0-1 (continuous)

**Run:**
```bash
python graders/manager_agent/model_based/manager_model_based_run_test.py
```

**Cost:** ~$0.15-0.30 (API calls to gpt-4o)

**Speed:** Slower (~2-3 minutes)

**Your Results:** ✅ **96% average score, 93.3% pass rate (14/15)**

---

### 3. Human (Manual Evaluation)

**Purpose:** Gold standard evaluation by domain expert

**Queries:** 5 carefully selected queries
- 3 reused from code-based/model-based (for comparison)
- 2 new edge cases designed for human judgment
- Focus on ambiguous and compound queries

**Evaluation Criteria (1-5 scale each):**
1. Routing Decision Correctness
2. Reasoning Clarity
3. Confidence Appropriateness
4. Overall Quality

**Pass Threshold:** Average score ≥ 3.0 (60%)

**Process:**
1. Run helper script to generate Manager responses
2. Review rubric for scoring guidelines
3. Score each query using evaluation form
4. Record results in JSON template

**Run:**
```bash
python graders/manager_agent/human/run_human_evaluation_helper.py
```

**Cost:** Free (your time: ~15-20 minutes)

**Speed:** Manual (~15-20 minutes total)

**Output:** Your manual scores and assessment

**Key Edge Cases:**
- "How much did everything cost in total?" - Ambiguous (needle vs summary)
- "I need to compare this claim's timeline... Can you save that reminder?" - Compound query
- "What's the difference between estimated and actual costs, and why?" - Needs both retrieval and synthesis

**See:** `human/README.md` for detailed evaluation guide

---

## Requirements

- Python 3.8+
- OpenAI API key in `.env` file
- Project dependencies installed

## Usage

### Standalone Mode

Run from project root:

```bash
# Code-based evaluation
python graders/manager_agent/code_based/manager_code_based_run_test.py

# Model-based evaluation
python graders/manager_agent/model_based/manager_model_based_run_test.py

# Human evaluation helper
python graders/manager_agent/human/run_human_evaluation_helper.py
```

### As Module (Future Integration)

```python
# Code-based
from graders.manager_agent.code_based.manager_code_based_grader import ManagerCodeBasedGrader
grader = ManagerCodeBasedGrader('manager_code_based_queries.json')
results = grader.run_evaluation(manager.classify_query)

# Model-based
from graders.manager_agent.model_based.manager_model_based_grader import ManagerModelBasedGrader
grader = ManagerModelBasedGrader('manager_model_based_queries.json', judge_model='gpt-4o')
results = grader.run_evaluation(manager.classify_query)

# Human - manual process, no direct API
```

## Results Format

All graders save detailed JSON results to their respective `results/` directories.

### Code-Based Results:
```json
{
  "evaluation_type": "code_based",
  "total_queries": 20,
  "passed": 20,
  "failed": 0,
  "accuracy": 1.0,
  "pass_rate": 100.0
}
```

### Model-Based Results:
```json
{
  "evaluation_type": "model_based",
  "total_queries": 15,
  "passed": 14,
  "failed": 1,
  "average_score": 0.960,
  "avg_routing_correctness": 0.967,
  "avg_reasoning_quality": 0.953,
  "avg_confidence_appropriateness": 0.960
}
```

### Human Results:
```json
{
  "evaluation_type": "human",
  "total_queries": 5,
  "passed": 0,
  "failed": 0,
  "pass_threshold": 3.0,
  "average_score": 0.0,
  "individual_results": [...]
}
```

## Performance Summary

| Grader Type | Queries | Status | Performance |
|-------------|---------|--------|-------------|
| Code-Based | 20 | ✅ Complete | 100% accuracy |
| Model-Based | 15 | ✅ Complete | 96% avg score |
| Human | 5 | 📝 Ready | Awaiting evaluation |

---

## Comparison & Insights

### Strengths:
- ✅ Perfect routing accuracy (code-based)
- ✅ Excellent reasoning quality (model-based)
- ✅ Well-calibrated confidence (model-based)

### What Human Evaluation Will Reveal:
- Edge case handling nuances
- Practical utility assessment
- Validation of automated graders
- Potential disagreements with automated scoring

---