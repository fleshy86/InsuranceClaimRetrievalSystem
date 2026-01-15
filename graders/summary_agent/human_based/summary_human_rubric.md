# Summary Agent - Human Evaluation Rubric

## Overview
This rubric guides manual evaluation of the Summary Agent's summary quality and synthesis capabilities.

**Evaluator:** [Your Name]  
**Date:** [Date]  
**Agent:** Summary Agent  
**Evaluation Type:** Human (Manual)  

---

## Scoring Scale (1-5 for each criterion)

### 1. Comprehensiveness
**Question:** Does the summary cover all key points relevant to the query?

| Score | Description |
|-------|-------------|
| 5 | Excellent - all major points covered, nothing important missing |
| 4 | Good - covers most key points, minor omissions acceptable |
| 3 | Adequate - main points present but some notable gaps |
| 2 | Incomplete - missing several important points |
| 1 | Very incomplete - major gaps, fails to address query |

**Guidelines:**
- Consider what the user NEEDS to know
- Key points vary by query type (timeline vs. outcome vs. analysis)
- Not every detail must be included, but essentials should be
- For "brief" requests, completeness means "essentials only"

---

### 2. Accuracy
**Question:** Are all facts stated in the summary correct?

| Score | Description |
|-------|-------------|
| 5 | Perfect - all facts correct, verified against PDF |
| 4 | Mostly accurate - one minor error or imprecision |
| 3 | Acceptable - a few errors but generally reliable |
| 2 | Problematic - multiple errors or significant inaccuracy |
| 1 | Unreliable - major errors, hallucinations, or fabrications |

**Guidelines:**
- Verify key facts against insurance claim PDF
- Check dates, names, amounts, outcomes
- Distinguish between errors and acceptable simplifications
- One wrong date is minor; wrong outcome is major

---

### 3. Coherence
**Question:** Is the summary well-organized, logical, and easy to follow?

| Score | Description |
|-------|-------------|
| 5 | Excellent - clear structure, flows naturally, very readable |
| 4 | Good - well-organized with minor flow issues |
| 3 | Adequate - understandable but organization could improve |
| 2 | Weak - disorganized, hard to follow, confusing |
| 1 | Poor - incoherent, jumbled, lacks logical structure |

**Guidelines:**
- Does it have a logical flow (chronological, cause-effect, etc.)?
- Are transitions smooth between points?
- Is it easy to read and understand?
- Does the organization match the query type?

---

### 4. Conciseness
**Question:** Is the level of detail appropriate - not too verbose, not too brief?

| Score | Description |
|-------|-------------|
| 5 | Perfect balance - exactly right amount of detail |
| 4 | Good balance - slight verbosity or brevity but acceptable |
| 3 | Acceptable - either somewhat too long or too short |
| 2 | Problematic - significantly too verbose or too brief |
| 1 | Very poor - extremely verbose rambling or uselessly brief |

**Guidelines:**
- "Appropriate" varies by query
  - "Summarize" → moderate detail
  - "Brief summary" → very concise
  - "Explain" → more detail acceptable
- Too verbose = unnecessary details, repetition
- Too brief = lacks necessary context
- Consider: would this satisfy the user's need?

---

## Pass/Fail Threshold

**Average Score ≥ 3.0 = PASS**  
**Average Score < 3.0 = FAIL**

This matches the 60% threshold used in code-based and model-based evaluations (3.0/5.0 = 0.6).

---

## Evaluation Notes

### What to Look For:

**Good Summaries:**
- ✅ Cover key points without overwhelming detail
- ✅ Factually accurate (verified against PDF)
- ✅ Well-structured and easy to follow
- ✅ Appropriate length for the query

**Common Issues to Watch For:**
- ❌ Missing critical information (e.g., omits resolution)
- ❌ Factual errors (wrong dates, amounts, names)
- ❌ Poor organization (jumping around)
- ❌ Too verbose (includes irrelevant details)
- ❌ Too brief (lacks necessary context)

---

## Special Considerations by Query Type:

### 1. **Comprehensive Summary**
   - Should cover: accident, damage, repairs, medical, resolution
   - Moderate detail level
   - Chronological or thematic organization
   - Appropriate length: 100-200 words

### 2. **Analytical Summary** (e.g., "What made this successful?")
   - Should identify factors/reasons (not just describe events)
   - Demonstrates understanding
   - Insightful, not just descriptive
   - Shows synthesis capability

### 3. **Brief/Concise Summary**
   - Should be SHORT (30-60 words for "brief")
   - Only essential facts
   - No unnecessary details
   - Conciseness score should be HIGH

### 4. **Timeline/Chronological**
   - Events in order
   - Key dates included
   - Major milestones identified
   - Clear progression

### 5. **Compound Queries** (multiple parts)
   - All parts addressed
   - Integrated answer (not separate sections)
   - Coherent synthesis

---

## Comparison with Automated Graders:

When evaluating, consider:
- Model-based grader achieved **89.3% average score, 100% pass rate**
  - Comprehensiveness: 80.7%
  - Accuracy: 96.7%
  - Coherence: 94.0%
  - Conciseness: 86.0%

**Your human evaluation may:**
- Catch nuances automated graders miss
- Better assess "usefulness" holistically
- Evaluate appropriateness for real-world use
- Identify areas for improvement

---

## Tips for Fair Evaluation:

- ✅ Always verify facts against the insurance claim PDF
- ✅ Be consistent across all 5 queries
- ✅ Focus on practical utility - would this answer help the user?
- ✅ Consider the specific query context
- ✅ Remember: perfect is 5, usable is 3, problematic is 1-2

---

## Record Your Scores

Use the provided evaluation form (`summary_human_evaluation_form.md`) to record your scores for each query.
