# Manager Agent - Human Evaluation

Manual evaluation of Manager Agent routing decisions by domain expert.

## Purpose

Human evaluation serves as the **gold standard** for assessing routing quality. While automated graders (code-based and model-based) are fast and consistent, humans can:

- ✅ Judge nuanced edge cases
- ✅ Evaluate practical utility
- ✅ Catch issues automated graders miss
- ✅ Validate automated grader reliability

## Files

```
human/
├── README.md                                    # This file
├── manager_human_queries.json                   # 5 evaluation queries
├── manager_human_rubric.md                      # Scoring guide (1-5 scale)
├── manager_human_evaluation_form.md             # Template for recording scores
├── manager_human_results_template.json          # JSON format for results
├── run_human_evaluation_helper.py               # Helper script
└── results/
    └── manager_human_results.json               # Your completed evaluation
```

## Queries

**5 queries total:**
- **3 reused** from code-based/model-based (for comparison)
- **2 new** designed specifically for human judgment

**Distribution:**
- 1 medium difficulty (baseline check)
- 4 hard difficulty (edge cases)

## Evaluation Process

### Step 1: Run Helper Script

```bash
python graders/manager_agent/human/run_human_evaluation_helper.py
```

This will:
- Run all 5 queries through Manager Agent
- Display routing decisions, reasoning, and confidence
- Optionally save responses to `manager_human_responses.txt` for reference

### Step 2: Review Rubric

Read `manager_human_rubric.md` to understand the 1-5 scoring scale for:
1. Routing Decision Correctness
2. Reasoning Clarity
3. Confidence Appropriateness
4. Overall Quality

**Pass threshold:** Average score ≥ 3.0 (60%)

### Step 3: Score Each Query

Use `manager_human_evaluation_form.md` to:
- Record Manager's responses
- Score each criterion (1-5)
- Calculate average per query
- Add your comments

### Step 4: Record Results

Fill in `manager_human_results_template.json` with your scores and save as:
```
graders/manager_agent/human/results/manager_human_results.json
```

## Scoring Guide

### 1-5 Scale Summary:

| Score | Meaning |
|-------|---------|
| 5 | Excellent - Perfect routing/reasoning |
| 4 | Good - Minor issues only |
| 3 | Acceptable - Works but could improve |
| 2 | Questionable - Notable problems |
| 1 | Poor - Significant issues |

### What to Look For:

**Good Routing:**
- Matches user intent (not just keywords)
- Considers query context
- Handles compound queries correctly

**Good Reasoning:**
- Specific to the query
- Explains WHY this agent was chosen
- Acknowledges ambiguity when present

**Good Confidence:**
- High for clear queries
- Medium for slight ambiguity
- Low for highly ambiguous queries

## Expected Time

**~15-20 minutes total:**
- 2-3 minutes to run helper script
- 10-15 minutes to score all 5 queries
- 2-3 minutes to record results

## Comparison with Automated Graders

After completing human evaluation, compare your results with:

**Code-Based:**
- Accuracy: 100% (20/20)
- Method: Exact routing match
- Speed: ~30 seconds

**Model-Based:**
- Pass Rate: 93.3% (14/15)
- Average Score: 0.96 (96%)
- Method: LLM-as-judge (gpt-4o)
- Speed: ~2-3 minutes

**Questions to Consider:**
- Did you agree with the automated graders?
- Did you catch any issues they missed?
- Were any edge cases scored differently?

## Key Edge Cases

### MGR-HUMAN-001
"How much did everything cost in total?"
- **Challenge:** Could be needle (just the number) or summary (with breakdown)
- **Focus:** Is summary the right choice?

### MGR-HUMAN-004
"I need to compare this claim's timeline with another case next week. Can you save that reminder for me?"
- **Challenge:** Contains "timeline" (summary keyword) but asks to save (memory operation)
- **Focus:** Does Manager prioritize intent over keywords?

### MGR-HUMAN-005
"What's the difference between the estimated and actual repair costs, and why?"
- **Challenge:** Asks for numbers AND explanation
- **Focus:** Does Manager recognize "why" makes this summary?

## Tips for Fair Evaluation

- ✅ Be consistent across all 5 queries
- ✅ Consider practical utility - would this routing help the user?
- ✅ Remember some queries have multiple valid interpretations
- ✅ Judge based on whether routing makes sense, not just if it matches expected
- ✅ Compare your scores with automated results afterward

## After Evaluation

Your human evaluation results will:
1. Validate automated grader reliability
2. Identify edge cases needing attention
3. Provide gold standard for comparison
4. Guide future improvements

---

**Ready to start?** Run the helper script and begin evaluating! 🎯
