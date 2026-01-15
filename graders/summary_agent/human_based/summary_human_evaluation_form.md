# Summary Agent - Human Evaluation Form

**Evaluator:** [Your Name]  
**Date:** [Date]  
**Model:** gpt-4o-mini (via LlamaIndex)  
**Evaluation Type:** Human (Manual)

---

## Instructions

1. Run each query through the Summary Agent
2. Review the summary for comprehensiveness, accuracy, coherence, and conciseness
3. Score each criterion on a 1-5 scale (see rubric)
4. Calculate average score for each query
5. Record overall pass/fail (≥3.0 = Pass)

---

## Query 1: SUMMARY-HUMAN-001

**Query:** "Summarize this insurance claim"

**Difficulty:** Easy (Comprehensive Summary - Baseline)

### Summary Agent's Response:
```
[Paste Summary Agent's answer here]
```

### Your Evaluation:

| Criterion | Score (1-5) | Notes |
|-----------|-------------|-------|
| Comprehensiveness | _____ | Covers main story: accident, repairs, medical, resolution? |
| Accuracy | _____ | All facts correct vs. PDF? |
| Coherence | _____ | Well-organized and easy to follow? |
| Conciseness | _____ | Appropriate detail level (not too long/short)? |
| **Average Score** | _____ | **Pass/Fail:** _____ |

**Comments:**
```
[Your detailed thoughts on this summary]
```

---

## Query 2: SUMMARY-HUMAN-002

**Query:** "What made this claim successful?"

**Difficulty:** Hard (Analytical Summary)

### Summary Agent's Response:
```
[Paste Summary Agent's answer here]
```

### Your Evaluation:

| Criterion | Score (1-5) | Notes |
|-----------|-------------|-------|
| Comprehensiveness | _____ | Identifies success factors (not just events)? |
| Accuracy | _____ | Facts correct? Shows understanding? |
| Coherence | _____ | Analytical flow clear? |
| Conciseness | _____ | Right detail level for analysis? |
| **Average Score** | _____ | **Pass/Fail:** _____ |

**Comments:**
```
[Your detailed thoughts - does it show insight vs. just describing events?]
```

---

## Query 3: SUMMARY-HUMAN-003

**Query:** "Give me a brief summary - just the essential facts"

**Difficulty:** Medium (Conciseness Test)

### Summary Agent's Response:
```
[Paste Summary Agent's answer here]
```

### Your Evaluation:

| Criterion | Score (1-5) | Notes |
|-----------|-------------|-------|
| Comprehensiveness | _____ | Essential facts included? |
| Accuracy | _____ | Facts correct? |
| Coherence | _____ | Clear despite brevity? |
| Conciseness | _____ | Actually brief? (This criterion heavily weighted!) |
| **Average Score** | _____ | **Pass/Fail:** _____ |

**Comments:**
```
[Is it truly brief as requested? Or too verbose?]
```

---

## Query 4: SUMMARY-HUMAN-004

**Query:** "How did this claim go from start to finish, and what were the main challenges?"

**Difficulty:** Hard (Compound Query - New)

### Summary Agent's Response:
```
[Paste Summary Agent's answer here]
```

### Your Evaluation:

| Criterion | Score (1-5) | Notes |
|-----------|-------------|-------|
| Comprehensiveness | _____ | Both parts addressed (narrative + challenges)? |
| Accuracy | _____ | Facts correct? |
| Coherence | _____ | Integrated answer (not two separate parts)? |
| Conciseness | _____ | Appropriate detail for compound query? |
| **Average Score** | _____ | **Pass/Fail:** _____ |

**Comments:**
```
[Does it handle both parts well? Are they synthesized coherently?]
```

---

## Query 5: SUMMARY-HUMAN-005

**Query:** "If you had to explain this claim to someone in 30 seconds, what would you say?"

**Difficulty:** Hard (Extreme Conciseness - New)

### Summary Agent's Response:
```
[Paste Summary Agent's answer here]
```

### Your Evaluation:

| Criterion | Score (1-5) | Notes |
|-----------|-------------|-------|
| Comprehensiveness | _____ | Core story captured despite brevity? |
| Accuracy | _____ | Facts correct? |
| Coherence | _____ | Clear and organized? |
| Conciseness | _____ | VERY SHORT as "30 seconds" implies? |
| **Average Score** | _____ | **Pass/Fail:** _____ |

**Comments:**
```
[Would this actually work as a 30-second explanation? Too long or appropriately brief?]
```

---

## Overall Summary

| Metric | Value |
|--------|-------|
| Total Queries | 5 |
| Passed | _____ |
| Failed | _____ |
| Average Score (All Queries) | _____ |
| Overall Pass Rate | _____% |

### Score Breakdown by Criterion:

| Criterion | Average Score |
|-----------|---------------|
| Comprehensiveness | _____ |
| Accuracy | _____ |
| Coherence | _____ |
| Conciseness | _____ |

---

## Overall Assessment

**Did the Summary Agent perform well overall?**
```
[Your overall thoughts on Summary Agent's summary quality]
```

**Key Strengths:**
- 
- 
- 

**Areas for Improvement:**
- 
- 
- 

**Comparison to Model-Based Grader:**
```
Model-Based: 100% pass rate (15/15), 89.3% avg score
  - Comprehensiveness: 80.7%
  - Accuracy: 96.7%
  - Coherence: 94.0%
  - Conciseness: 86.0%

How did your human evaluation compare?
Did you find issues the model-based grader missed?
Or did the agent perform better than automated scoring suggests?
```

---

## Next Steps

After completing this evaluation:

1. Convert your scores to JSON format (see `summary_human_results_template.json`)
2. Save to: `graders/summary_agent/human/results/summary_human_results.json`
3. Compare with model-based results
4. Document any insights or recommendations

---

**Evaluation Completed:** [Date & Time]  
**Total Time Spent:** _____ minutes
