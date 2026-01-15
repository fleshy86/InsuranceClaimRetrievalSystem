# Agent Evaluation Framework

Comprehensive evaluation system for the Insurance Claim Retrieval System's three agents: Manager (router), Needle (factual retrieval), and Summary (overview generation).

---

## 📁 Directory Structure

```
graders/
├── README.md                           # This file (Master overview)
├── manager_agent/
│   ├── README.md                       # Manager-specific evaluation guide
│   ├── code_based/                     # Deterministic routing checks
│   ├── model_based/                    # LLM-as-judge routing quality
│   └── human/                          # Manual expert evaluation
├── needle_agent/
│   ├── README.md                       # Needle-specific evaluation guide
│   ├── code_based/                     # Exact fact matching
│   ├── model_based/                    # LLM-as-judge factual accuracy
│   └── human/                          # Manual expert evaluation
└── summary_agent/
    ├── README.md                       # Summary-specific evaluation guide
    ├── model_based/                    # LLM-as-judge summary quality
    └── human/                          # Manual expert evaluation
```

---

## 🎯 Overview

This evaluation framework assesses three specialized agents in the insurance claim retrieval system:

### **Manager Agent** (Router)
- **Purpose:** Routes queries to appropriate agent (Needle, Summary, or Memory)
- **Evaluated on:** Routing accuracy, reasoning quality, confidence calibration
- **Evaluations:** Code-based, Model-based, Human

### **Needle Agent** (Factual Retrieval)
- **Purpose:** Retrieves specific facts (dates, amounts, codes, identifiers)
- **Evaluated on:** Factual accuracy, completeness, precision
- **Evaluations:** Code-based, Model-based, Human

### **Summary Agent** (Overview Generation)
- **Purpose:** Generates summaries, timelines, and analytical overviews
- **Evaluated on:** Comprehensiveness, accuracy, coherence, conciseness
- **Evaluations:** Model-based, Human (no code-based - summaries can't be exact-matched)

---

## 📊 Evaluation Types

### 1. **Code-Based** (Deterministic)
- **Purpose:** Fast, automated checks with exact matching
- **Cost:** Free (no API calls)
- **Speed:** ~30 seconds
- **Use for:** Manager routing, Needle factual retrieval
- **Not for:** Summary (no exact match possible)

### 2. **Model-Based** (LLM-as-Judge)
- **Purpose:** Intelligent evaluation using gpt-4o as judge
- **Cost:** $0.15-0.50 per agent (15 queries)
- **Speed:** ~2-3 minutes
- **Use for:** All agents (Manager, Needle, Summary)

### 3. **Human** (Manual Expert)
- **Purpose:** Gold standard evaluation by domain expert
- **Cost:** Your time (~15-20 minutes per agent)
- **Speed:** Manual
- **Use for:** All agents - validates automated graders

---

## 🚀 Quick Start

### Run Evaluation via main.py

```bash
# Manager Agent evaluations
python main.py --eval manager code_based      # Routing accuracy check
python main.py --eval manager model_based     # Routing quality assessment
python main.py --eval manager human           # Instructions for manual eval

# Needle Agent evaluations
python main.py --eval needle code_based       # Factual accuracy check
python main.py --eval needle model_based      # Retrieval quality assessment
python main.py --eval needle human            # Instructions for manual eval

# Summary Agent evaluations
python main.py --eval summary model_based     # Summary quality assessment
python main.py --eval summary human           # Instructions for manual eval
```

### Run Evaluation Directly

```bash
# Code-based
python graders/manager_agent/code_based/manager_code_based_run_test.py
python graders/needle_agent/code_based/needle_code_based_run_test.py

# Model-based
python graders/manager_agent/model_based/manager_model_based_run_test.py
python graders/needle_agent/model_based/needle_model_based_run_test.py
python graders/summary_agent/model_based/summary_model_based_run_test.py

# Human (helper to generate responses for manual review)
python graders/manager_agent/human/run_human_evaluation_helper.py
python graders/needle_agent/human/run_human_evaluation_helper.py
python graders/summary_agent/human/run_human_evaluation_helper.py
```

---

## 📈 Performance Summary

| Agent | Code-Based | Model-Based | Human | Overall Status |
|-------|------------|-------------|-------|----------------|
| **Manager** | ✅ 100% (20/20) | ✅ 96% (14/15) | 📝 Ready | **Excellent** |
| **Needle** | ✅ 90% (18/20) | ✅ 74% (11/15) | 📝 Ready | **Good** |
| **Summary** | N/A | ✅ 89% (15/15, 100% pass) | 📝 Ready | **Excellent** |

### Detailed Breakdown

#### Manager Agent
- **Routing Accuracy:** Perfect (100%)
- **Reasoning Quality:** Excellent (95.3%)
- **Confidence Calibration:** Excellent (96.0%)
- **Key Strength:** Zero routing errors across all query types

#### Needle Agent  
- **Factual Accuracy:** Good (66.7% in model-based)
- **Completeness:** Good (76.7%)
- **Precision:** Excellent (80.0%)
- **Key Challenge:** Some retrieval gaps for buried details

#### Summary Agent
- **Comprehensiveness:** Good (80.7%)
- **Accuracy:** Excellent (96.7%)
- **Coherence:** Excellent (94.0%)
- **Conciseness:** Good (86.0%)
- **Key Strength:** 100% pass rate, no failed summaries

---

## 🎓 Evaluation Methodology

### Query Distribution

**Manager Agent (20 queries):**
- 8 Needle queries (40%)
- 8 Summary queries (40%)
- 4 Memory queries (20%)

**Needle Agent (20 queries):**
- Financial: 4 queries
- Identifiers: 6 queries  
- Measurements: 4 queries
- Medical: 2 queries
- Other: 4 queries

**Summary Agent (15 queries):**
- Comprehensive summaries: 3 queries
- Timelines: 2 queries
- Analytical: 3 queries
- Focused (medical, financial, etc.): 4 queries
- Conciseness tests: 3 queries

### Pass Thresholds

- **Code-Based:** Binary (Pass/Fail)
- **Model-Based:** ≥0.6 (60%) average score
- **Human:** ≥3.0 out of 5.0 (60%)

---

## 💰 Cost Information

### Per Evaluation Run

| Evaluation Type | Manager | Needle | Summary | Total |
|-----------------|---------|--------|---------|-------|
| **Code-Based** | Free | Free | N/A | Free |
| **Model-Based** | ~$0.15 | ~$0.20 | ~$0.23 | ~$0.58 |
| **Human** | 15-20 min | 15-20 min | 15-20 min | 45-60 min |

### Total Project Cost
- **All Automated Tests:** ~$0.58
- **Your Time (Human):** ~1 hour total
- **Very cost-effective!** ✅

---

## 📋 Requirements

### System Requirements
- Python 3.8+
- OpenAI API key (in `.env` file)
- Project dependencies installed

### For Code-Based Evaluations
- Manager Agent functional
- Needle Agent functional
- Query files present

### For Model-Based Evaluations
- All agents functional
- gpt-4o API access
- Insurance claim PDF (for Summary Agent judge)

### For Human Evaluations
- Agents functional (to generate responses)
- Rubric understanding
- 15-20 minutes per agent
- Insurance claim PDF for fact-checking

---

## 🔍 Detailed Agent Guides

For comprehensive documentation on each agent's evaluation:

- **Manager Agent:** See `graders/manager_agent/README.md`
- **Needle Agent:** See `graders/needle_agent/README.md`
- **Summary Agent:** See `graders/summary_agent/README.md`

Each README contains:
- Agent-specific evaluation details
- Query examples and rationale
- Performance analysis
- Edge cases and challenges
- Recommendations for improvement

---

## 🎯 Key Insights

### What Works Well

**Manager Agent:**
- ✅ Perfect routing accuracy
- ✅ Clear reasoning for decisions
- ✅ Well-calibrated confidence levels
- ✅ Handles compound queries correctly

**Needle Agent:**
- ✅ Excellent precision when facts are found
- ✅ Strong performance on identifiers and codes
- ✅ Good at extracting structured data
- ⚠️ Some gaps on deeply buried details

**Summary Agent:**
- ✅ 100% pass rate (no failed summaries)
- ✅ Excellent factual accuracy
- ✅ Strong coherence and organization
- ✅ Adapts detail level to query type

### Areas for Improvement

**Needle Agent:**
- Improve retrieval of deeply nested information
- Better handling of compound factual queries
- Enhance completeness for multi-part facts

**Summary Agent:**
- Increase comprehensiveness for "brief" summaries
- Maintain conciseness for open-ended queries

---

## 📁 Results Storage

All evaluation results are saved in their respective `results/` directories:

```
graders/
├── manager_agent/
│   ├── code_based/results/
│   ├── model_based/results/
│   └── human/results/
├── needle_agent/
│   ├── code_based/results/
│   ├── model_based/results/
│   └── human/results/
└── summary_agent/
    ├── model_based/results/
    └── human/results/
```

Results are stored as JSON files with:
- Individual query results
- Aggregate statistics
- Timestamps
- Detailed scoring breakdowns

---

## 🔄 Running All Evaluations

### Automated Evaluations (Code-Based + Model-Based)

```bash
# Manager
python main.py --eval manager code_based
python main.py --eval manager model_based

# Needle
python main.py --eval needle code_based
python main.py --eval needle model_based

# Summary
python main.py --eval summary model_based

# Total time: ~5-6 minutes
# Total cost: ~$0.58
```

### Human Evaluations (Manual)

```bash
# Generate responses for manual review
python main.py --eval manager human
python main.py --eval needle human
python main.py --eval summary human

# Then manually:
# 1. Review each agent's rubric
# 2. Score each response (5 queries per agent)
# 3. Record in results template

# Total time: ~45-60 minutes
```

---

## 🛠️ Troubleshooting

### Common Issues

**"Test runner not found"**
- Ensure you're running from project root
- Check file paths match the directory structure

**"Agent initialization failed"**
- Verify indexes are built (`storage/` directories exist)
- Check `.env` file has OpenAI API key
- Run `python build_indexes.py` if needed

**"API key not found"**
- Create `.env` file in project root
- Add: `OPENAI_API_KEY=your_key_here`

**Model-based evaluation costs concern**
- All evaluations total ~$0.58 (very affordable)
- Costs are clearly documented in each evaluation
- Can run code-based tests for free first

---

## 📚 Additional Resources

### Documentation
- Main System: See `README.md` in project root
- Each Agent: See agent-specific READMEs in their directories
- Evaluation Design: See individual grader `.py` files (heavily commented)

### Files Organization
- **Queries:** `*_queries.json` files (query definitions and metadata)
- **Graders:** `*_grader.py` files (evaluation logic)
- **Runners:** `*_run_test.py` files (execution scripts)
- **Results:** `results/*.json` files (evaluation outputs)
- **Human:** `*_rubric.md`, `*_evaluation_form.md` (manual evaluation guides)

---

## 🎓 Evaluation Philosophy

This framework balances three approaches:

1. **Code-Based:** Fast, free, objective - for clear-cut cases
2. **Model-Based:** Intelligent, nuanced - for quality assessment  
3. **Human:** Gold standard, flexible - for validation and edge cases

Using all three provides:
- ✅ Confidence in automated results (validated by humans)
- ✅ Identification of edge cases and failure modes
- ✅ Actionable insights for improvement
- ✅ Cost-effective comprehensive evaluation

---

## 📞 Support

For questions or issues:
1. Check agent-specific READMEs for detailed information
2. Review grader `.py` files for implementation details
3. Examine query `.json` files for test case rationale

---