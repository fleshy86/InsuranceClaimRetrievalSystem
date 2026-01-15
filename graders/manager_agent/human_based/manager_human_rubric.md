# Manager Agent - Human Evaluation Rubric

## Overview
This rubric guides manual evaluation of the Manager Agent's routing decisions.

**Evaluator:** [Your Name]  
**Date:** [Date]  
**Agent:** Manager Agent  
**Evaluation Type:** Human (Manual)  

---

## Scoring Scale (1-5 for each criterion)

### 1. Routing Decision Correctness
**Question:** Did the Manager route to the appropriate agent?

| Score | Description |
|-------|-------------|
| 5 | Perfect routing - clearly the best choice |
| 4 | Good routing - appropriate, though alternatives might exist |
| 3 | Acceptable routing - reasonable but not ideal |
| 2 | Questionable routing - likely incorrect, but defensible |
| 1 | Wrong routing - clearly incorrect choice |

---

### 2. Reasoning Clarity
**Question:** Is the Manager's reasoning clear and understandable?

| Score | Description |
|-------|-------------|
| 5 | Excellent - reasoning is clear, logical, and specific to the query |
| 4 | Good - reasoning makes sense and explains the decision |
| 3 | Adequate - reasoning is present but could be clearer |
| 2 | Weak - reasoning is vague or generic |
| 1 | Poor - reasoning is unclear or missing |

---

### 3. Confidence Appropriateness
**Question:** Is the confidence level (High/Medium/Low) justified?

| Score | Description |
|-------|-------------|
| 5 | Perfect calibration - confidence matches query ambiguity |
| 4 | Well calibrated - confidence is appropriate |
| 3 | Acceptable - confidence is reasonable |
| 2 | Miscalibrated - confidence too high or too low |
| 1 | Badly miscalibrated - confidence contradicts query difficulty |

**Guidelines:**
- **High confidence** → Clear, unambiguous queries
- **Medium confidence** → Some ambiguity but clear primary intent
- **Low confidence** → Highly ambiguous, multiple valid interpretations

---

### 4. Overall Quality
**Question:** Your holistic assessment of this routing decision

| Score | Description |
|-------|-------------|
| 5 | Excellent - would trust this routing completely |
| 4 | Good - minor issues but generally solid |
| 3 | Acceptable - works but has room for improvement |
| 2 | Needs improvement - notable issues |
| 1 | Unacceptable - significant problems |

---

## Pass/Fail Threshold

**Average Score ≥ 3.0 = PASS**  
**Average Score < 3.0 = FAIL**

This matches the 60% threshold used in code-based and model-based evaluations (3.0/5.0 = 0.6).

---

## Evaluation Notes

### What to Look For:

**Good Routing:**
- ✅ Matches user intent (not just keywords)
- ✅ Considers query context
- ✅ Recognizes compound queries
- ✅ Handles ambiguity appropriately

**Good Reasoning:**
- ✅ Specific to the query (not generic)
- ✅ Explains WHY this agent was chosen
- ✅ Acknowledges ambiguity if present
- ✅ References key query features

**Good Confidence:**
- ✅ High for clear queries (e.g., "What was the odometer reading?")
- ✅ Medium for slightly ambiguous queries
- ✅ Low for highly ambiguous queries (e.g., "How much did everything cost?")

---

## Common Edge Cases to Consider:

1. **Keyword vs. Intent**
   - Query mentions "timeline" but wants to save a note
   - Primary intent should override keyword matching

2. **Numbers with Context**
   - "What was the total cost?" → Could be needle or summary
   - If breakdown/explanation needed → Summary
   - If just the number → Needle

3. **Yes/No Questions**
   - "Were there complications?" → Needs context, likely Summary
   - "Does the report mention X?" → Specific check, likely Needle

4. **Compound Queries**
   - "What's the cost and why did it increase?" → Summary (needs explanation)
   - Multiple parts with different needs → Choose based on primary intent

---

## Tips for Fair Evaluation:

- ✅ Judge based on whether the routing would give the user what they need
- ✅ Consider alternative interpretations before marking as wrong
- ✅ Be consistent across all 5 queries
- ✅ Focus on practical utility, not just technical correctness
- ✅ Remember: some queries genuinely have multiple valid answers

---

## Record Your Scores

Use the provided evaluation form (`manager_human_evaluation_form.md`) to record your scores for each query.
