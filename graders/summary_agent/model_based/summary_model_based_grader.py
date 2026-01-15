"""
Summary Agent - Model-Based Grader (LLM-as-Judge)
===================================================
Evaluates Summary Agent responses using GPT-4o as a judge with rubric-based scoring.

IMPORTANT DESIGN DECISION - WHY THE JUDGE NEEDS THE PDF:
---------------------------------------------------------
Unlike code-based graders (exact match) or needle agents (specific facts), evaluating
SUMMARIES requires the judge to have access to the source document. Here's why:

1. ACCURACY VERIFICATION:
   - The judge must verify that facts in the summary are correct
   - Without the PDF, the judge can't detect hallucinations or errors
   - Example: If Summary Agent says "accident happened on Oct 20" but PDF says "Oct 15",
     the judge NEEDS the PDF to catch this error

2. COMPREHENSIVENESS CHECK:
   - The judge must determine if key points were missed
   - Without the PDF, the judge can't know what SHOULD have been included
   - Example: If the summary omits subrogation recovery, judge needs PDF to know this
     was an important element that should have been mentioned

3. APPROPRIATE DETAIL LEVEL:
   - The judge must assess if the summary is too brief or too verbose
   - Without the PDF, the judge can't gauge what's "appropriate" for the content
   - Example: A 50-word summary of a 15-page claim might be too brief, but judge
     needs to see the source to determine this

COST IMPLICATIONS:
------------------
Including the full PDF in each judge evaluation has token costs:

Input tokens per evaluation:
- Insurance PDF: ~12,000 tokens
- Judge prompt template: ~300 tokens  
- Query + Agent answer: ~500 tokens
- TOTAL INPUT: ~12,800 tokens per query

Output tokens per evaluation:
- Judge's response (scores + reasoning): ~200 tokens

For 15 queries:
- Input: 15 × 12,800 = 192,000 tokens
- Output: 15 × 200 = 3,000 tokens

Cost (gpt-4o pricing as of Jan 2025):
- Input: $2.50 per 1M tokens → 192,000 / 1M × $2.50 = $0.48
- Output: $10.00 per 1M tokens → 3,000 / 1M × $10.00 = $0.03
- TOTAL: ~$0.51 for all 15 queries (very affordable!)

ALTERNATIVE APPROACH (NOT RECOMMENDED):
----------------------------------------
If you want to avoid including the PDF, you could:
1. Have the judge evaluate "blindly" based only on the summary text
2. This would save tokens (~$0.45 per 15 queries)
3. BUT: You lose the ability to verify accuracy and comprehensiveness objectively

The trade-off is NOT worth it because:
- We'd only save ~50 cents
- Evaluation quality would be significantly worse
- We couldn't trust the accuracy scores
- The whole evaluation becomes subjective guessing

CONCLUSION:
-----------
We include the PDF in the judge prompt. The small cost (~$0.51) is worth it for
rigorous, objective evaluation of summary quality.

Evaluation Criteria:
--------------------
1. Comprehensiveness (0-1): Does it cover all key points?
2. Accuracy (0-1): Are all facts correct vs. the reference document?
3. Coherence (0-1): Is it well-organized and logical?
4. Conciseness (0-1): Appropriate level of detail (not too verbose/brief)?

Overall Score = Average of 4 criteria
Pass Threshold = 0.6 (60%)
"""

import json
from openai import OpenAI
from typing import Dict, List
import os

class SummaryModelBasedGrader:
    """
    LLM-as-judge grader for evaluating Summary Agent responses.
    Uses GPT-4o with rubric-based scoring.
    """
    
    def __init__(
        self,
        judge_model: str = "gpt-4o",
        pass_threshold: float = 0.6,
        reference_document: str = None
    ):
        """
        Initialize the grader.
        
        Args:
            judge_model: Model to use as judge (default: gpt-4o)
            pass_threshold: Minimum average score to pass (default: 0.6)
            reference_document: Full text of insurance claim PDF for verification
        """
        self.judge_model = judge_model
        self.pass_threshold = pass_threshold
        self.reference_document = reference_document
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        if not self.reference_document:
            raise ValueError(
                "Reference document is required for Summary Agent evaluation. "
                "The judge needs the source PDF to verify accuracy and comprehensiveness."
            )
    
    def _build_judge_prompt(
        self,
        query: str,
        agent_answer: str,
        expected_elements: List[str]
    ) -> str:
        """
        Build the prompt for the LLM judge.
        
        Args:
            query: Original query
            agent_answer: Summary Agent's response
            expected_elements: Key elements that should be covered
            
        Returns:
            Formatted judge prompt
        """
        prompt = f"""You are an expert evaluator assessing the quality of a Summary Agent's response to an insurance claim query.

REFERENCE DOCUMENT (Insurance Claim):
{self.reference_document}

---

USER'S QUERY: "{query}"

SUMMARY AGENT'S ANSWER:
{agent_answer}

EXPECTED KEY ELEMENTS (guidance, not exhaustive):
{chr(10).join(f"- {elem}" for elem in expected_elements)}

---

EVALUATION TASK:
Evaluate the Summary Agent's answer on the following criteria. Score each criterion from 0.0 to 1.0:

1. COMPREHENSIVENESS (0-1):
   - Does the summary cover the key points relevant to the query?
   - Are important details included?
   - Is anything critical missing?
   
   Scoring guide:
   - 1.0 = All key points covered comprehensively
   - 0.7-0.9 = Most key points covered, minor omissions
   - 0.4-0.6 = Some key points covered, notable gaps
   - 0.1-0.3 = Major gaps, many key points missing
   - 0.0 = Almost no relevant information provided

2. ACCURACY (0-1):
   - Are all facts stated in the summary correct according to the reference document?
   - Are there any hallucinations, fabrications, or errors?
   - Are dates, names, amounts, and other details accurate?
   
   Scoring guide:
   - 1.0 = All facts are correct, no errors
   - 0.7-0.9 = Minor inaccuracies that don't affect main points
   - 0.4-0.6 = Some notable errors or incorrect details
   - 0.1-0.3 = Multiple significant errors
   - 0.0 = Mostly incorrect or fabricated information

3. COHERENCE (0-1):
   - Is the summary well-organized and logical?
   - Does it flow naturally?
   - Is it easy to follow and understand?
   
   Scoring guide:
   - 1.0 = Excellent organization, very clear and logical
   - 0.7-0.9 = Good organization, generally clear
   - 0.4-0.6 = Acceptable but could be better organized
   - 0.1-0.3 = Poor organization, hard to follow
   - 0.0 = Incoherent or confusing

4. CONCISENESS (0-1):
   - Is the level of detail appropriate for the query?
   - Not too verbose (rambling, unnecessary details)?
   - Not too brief (missing context, too terse)?
   
   Scoring guide:
   - 1.0 = Perfect balance of detail and conciseness
   - 0.7-0.9 = Good balance, minor verbosity or brevity issues
   - 0.4-0.6 = Somewhat too verbose or too brief
   - 0.1-0.3 = Significantly too verbose or too brief
   - 0.0 = Extremely verbose or uselessly brief

---

IMPORTANT GUIDELINES:
- Base your evaluation on the REFERENCE DOCUMENT provided above
- For Accuracy: Verify every fact against the reference document
- For Comprehensiveness: Check if key elements from the reference are included
- Be objective and consistent
- Provide specific reasoning for your scores

OUTPUT FORMAT:
Return your evaluation as a JSON object with this exact structure:
{{
  "comprehensiveness": <score 0.0-1.0>,
  "accuracy": <score 0.0-1.0>,
  "coherence": <score 0.0-1.0>,
  "conciseness": <score 0.0-1.0>,
  "reasoning": "<detailed explanation of your scoring>"
}}

Return ONLY the JSON object, no other text.
"""
        return prompt
    
    def evaluate_response(
        self,
        query: str,
        agent_answer: str,
        expected_elements: List[str]
    ) -> Dict:
        """
        Evaluate a single Summary Agent response.
        
        Args:
            query: Original query
            agent_answer: Summary Agent's response
            expected_elements: Key elements that should be covered
            
        Returns:
            Dictionary with scores, overall score, pass/fail, and reasoning
        """
        # Build judge prompt
        judge_prompt = self._build_judge_prompt(query, agent_answer, expected_elements)
        
        # Call LLM judge
        try:
            response = self.client.chat.completions.create(
                model=self.judge_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert evaluator. Return only valid JSON."
                    },
                    {
                        "role": "user",
                        "content": judge_prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.0  # Deterministic evaluation
            )
            
            # Parse response
            result = json.loads(response.choices[0].message.content)
            
            # Calculate overall score
            overall_score = (
                result["comprehensiveness"] +
                result["accuracy"] +
                result["coherence"] +
                result["conciseness"]
            ) / 4.0
            
            # Determine pass/fail
            passed = overall_score >= self.pass_threshold
            
            return {
                "scores": {
                    "comprehensiveness": result["comprehensiveness"],
                    "accuracy": result["accuracy"],
                    "coherence": result["coherence"],
                    "conciseness": result["conciseness"]
                },
                "overall_score": overall_score,
                "passed": passed,
                "reasoning": result["reasoning"]
            }
            
        except Exception as e:
            print(f"Error during evaluation: {e}")
            return {
                "scores": {
                    "comprehensiveness": 0.0,
                    "accuracy": 0.0,
                    "coherence": 0.0,
                    "conciseness": 0.0
                },
                "overall_score": 0.0,
                "passed": False,
                "reasoning": f"Evaluation failed: {str(e)}"
            }
    
    def evaluate_batch(
        self,
        queries_data: List[Dict]
    ) -> Dict:
        """
        Evaluate multiple queries.
        
        Args:
            queries_data: List of query dictionaries with:
                - query: The query string
                - agent_answer: Summary Agent's response
                - expected_elements: Key elements to cover
                - query_id: Query identifier
                
        Returns:
            Dictionary with results for all queries
        """
        results = []
        
        for query_data in queries_data:
            print(f"\nEvaluating {query_data['query_id']}...")
            
            result = self.evaluate_response(
                query=query_data['query'],
                agent_answer=query_data['agent_answer'],
                expected_elements=query_data.get('expected_elements', [])
            )
            
            results.append({
                "query_id": query_data['query_id'],
                "query": query_data['query'],
                "agent_answer": query_data['agent_answer'],
                "evaluation": result
            })
            
            status = "✓ PASS" if result['passed'] else "✗ FAIL"
            print(f"  {status} - Score: {result['overall_score']:.3f}")
        
        # Calculate aggregate statistics
        total_queries = len(results)
        passed_queries = sum(1 for r in results if r['evaluation']['passed'])
        
        avg_comprehensiveness = sum(r['evaluation']['scores']['comprehensiveness'] for r in results) / total_queries
        avg_accuracy = sum(r['evaluation']['scores']['accuracy'] for r in results) / total_queries
        avg_coherence = sum(r['evaluation']['scores']['coherence'] for r in results) / total_queries
        avg_conciseness = sum(r['evaluation']['scores']['conciseness'] for r in results) / total_queries
        avg_overall = sum(r['evaluation']['overall_score'] for r in results) / total_queries
        
        return {
            "results": results,
            "summary": {
                "total_queries": total_queries,
                "passed": passed_queries,
                "failed": total_queries - passed_queries,
                "pass_rate": passed_queries / total_queries,
                "average_scores": {
                    "comprehensiveness": avg_comprehensiveness,
                    "accuracy": avg_accuracy,
                    "coherence": avg_coherence,
                    "conciseness": avg_conciseness,
                    "overall": avg_overall
                }
            }
        }
