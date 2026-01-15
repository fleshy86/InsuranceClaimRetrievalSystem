# Needle Agent - Human Evaluation Rubric

## Overview
This rubric guides manual evaluation of the Needle Agent's factual retrieval accuracy.

**Evaluator:** [Your Name]  
**Date:** [Date]  
**Agent:** Needle Agent  
**Evaluation Type:** Human (Manual)  

---

## Scoring Scale (1-5 for each criterion)

### 1. Factual Accuracy
**Question:** Is the retrieved fact correct and matches the source document?

| Score | Description |
|-------|-------------|
| 5 | Perfect - fact is completely accurate, matches source exactly |
| 4 | Good - fact is accurate with minor formatting variations |
| 3 | Acceptable - fact is substantially correct but may have small errors |
| 2 | Questionable - fact has notable inaccuracies or is partially wrong |
| 1 | Wrong - fact is incorrect or contradicts source document |

**Guidelines:**
- Check exact values (numbers, codes, identifiers)
- Verify names, dates, and measurements
- Compare against the insurance claim PDF

---

### 2. Completeness
**Question:** Does the answer include all necessary details from the query?

| Score | Description |
|-------|-------------|
| 5 | Complete - all requested information provided |
| 4 | Mostly complete - minor details may be missing but essentials present |
| 3 | Adequate - key facts present but lacks some requested details |
| 2 | Incomplete - missing significant portions of requested information |
| 1 | Severely incomplete - only partial answer or missing critical facts |

**Guidelines:**
- For compound queries, all parts must be answered
- Check if units are included (e.g., "$", "BPM", "hours")
- Verify context details when relevant

---

### 3. Precision
**Question:** Is the answer specific and exact (not vague or approximate)?

| Score | Description |
|-------|-------------|
| 5 | Highly precise - exact values, specific details, no approximations |
| 4 | Precise - specific information with minor generalizations |
| 3 | Moderately precise - mostly specific but some vagueness |
| 2 | Imprecise - uses approximations, ranges, or vague language |
| 1 | Very vague - lacks specificity, uses general terms only |

**Guidelines:**
- Exact numbers preferred over ranges (e.g., "42.5 hours" not "about 40 hours")
- Specific codes/IDs preferred (e.g., "S13.4XXA" not just "cervical strain code")
- Avoid "approximately", "around", "several" unless source document uses these terms

---

### 4. Overall Quality
**Question:** Your holistic assessment of this factual retrieval

| Score | Description |
|-------|-------------|
| 5 | Excellent - would trust this answer completely for documentation |
| 4 | Good - reliable answer with minor issues |
| 3 | Acceptable - usable but has room for improvement |
| 2 | Needs improvement - notable issues affect reliability |
| 1 | Unacceptable - significant problems, answer not reliable |

---

## Pass/Fail Threshold

**Average Score ≥ 3.0 = PASS**  
**Average Score < 3.0 = FAIL**

This matches the 60% threshold used in code-based and model-based evaluations (3.0/5.0 = 0.6).

---

## Evaluation Notes

### What to Look For:

**Good Factual Retrieval:**
- ✅ Exact values from source document
- ✅ No hallucination or invention of facts
- ✅ Proper formatting (units, symbols, codes)
- ✅ Context provided when helpful

**Complete Answers:**
- ✅ All parts of compound queries addressed
- ✅ No omitted details
- ✅ Units and qualifiers included
- ✅ Source location identifiable

**Precise Answers:**
- ✅ Specific numbers (not ranges)
- ✅ Exact codes/identifiers
- ✅ No unnecessary hedging
- ✅ Clear and unambiguous

---

## Common Edge Cases to Consider:

1. **Alternative Formats**
   - "$10,112.63" vs "10112.63" vs "$10,112" - All acceptable if core value correct
   - "S13.4XXA" vs "ICD-10: S13.4XXA" - Both acceptable

2. **Compound Queries**
   - "Who was the adjuster and what was their ID?" - Needs BOTH pieces
   - Partial answers should be scored lower on Completeness

3. **Calculated/Synthesized Facts**
   - "What was final out-of-pocket cost?" - Requires understanding refund
   - Should the agent retrieve the calculation or just the final number?

4. **Buried Details**
   - Heart rate in lengthy PT notes - Tests true needle-in-haystack ability
   - Accuracy matters more than speed for human evaluation

---

## Comparison with Automated Graders:

When evaluating, consider:
- Code-based grader achieved **90% accuracy** (18/20)
- Model-based grader achieved **73.3% pass rate**, average 0.744
  - Factual Accuracy: 0.667 (weakest)
  - Completeness: 0.767
  - Precision: 0.800 (strongest)

**Your human evaluation may:**
- Identify errors missed by automated graders
- Recognize semantic equivalence better than code-based checks
- Assess context and usefulness more holistically
- Catch hallucinations or partial retrievals

---

## Tips for Fair Evaluation:

- ✅ Always verify answers against the insurance claim PDF
- ✅ Be consistent in your scoring across all 5 queries
- ✅ Focus on practical utility - would this answer be useful in real work?
- ✅ Consider whether alternative formats are acceptable
- ✅ Remember: perfect is 5, usable is 3, unreliable is 1-2

---

## Record Your Scores

Use the provided evaluation form (`needle_human_evaluation_form.md`) to record your scores for each query.
