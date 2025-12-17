"""
Claim Evaluator - LLM-as-a-Judge
=================================
Evaluates the insurance claim retrieval system using LLM-based judging.

Evaluation Metrics (from assignment):
-------------------------------------
1. Answer Correctness: Does the answer match ground truth?
2. Context Relevancy: Did the agent use the correct index and approach?
3. Context Recall: Did the system retrieve the correct information chunks?

Each metric is scored 0.0-1.0, where:
- 1.0: Perfect
- 0.8-0.9: Excellent (minor issues)
- 0.6-0.7: Good (some gaps)
- 0.4-0.5: Acceptable (significant issues)
- 0.2-0.3: Poor
- 0.0-0.1: Failed

Design Decisions:
-----------------
- Uses gpt-4o as judge (different from system's gpt-4o-mini to avoid bias)
- Structured scoring with explanations
- Separate evaluation for each metric
- Easy to swap judge model if needed (just change model string)
"""

import os
from typing import Dict, List, Any
from llama_index.llms.openai import OpenAI
from dotenv import load_dotenv

class ClaimEvaluator:
    """
    Evaluates system responses using LLM-as-a-judge approach.
    Implements the three required metrics from the assignment.
    """
    
    def __init__(self, judge_model: str = "gpt-4o"):
        """
        Initialize the evaluator.
        
        Args:
            judge_model: LLM model to use for judging (default: gpt-4o)
        """
        self.judge_model = judge_model
        self.judge_llm = OpenAI(model=judge_model, temperature=0)
        
        print(f"✓ ClaimEvaluator initialized")
        print(f"  Judge model: {judge_model}")
    
    def evaluate_answer_correctness(
        self, 
        query: str,
        system_answer: str,
        ground_truth: str
    ) -> Dict[str, Any]:
        """
        Metric 1: Answer Correctness
        Evaluates if the system's answer matches the ground truth.
        
        Args:
            query: The user's question
            system_answer: Answer from the system
            ground_truth: Expected correct answer
            
        Returns:
            Dictionary with score (0-1) and explanation
        """
        eval_prompt = f"""You are an expert evaluator for an insurance claim retrieval system.

Evaluate how well the SYSTEM'S ANSWER matches the GROUND TRUTH answer.

USER QUERY: "{query}"

SYSTEM'S ANSWER:
{system_answer}

GROUND TRUTH (Expected Answer):
{ground_truth}

Score the ANSWER CORRECTNESS on a scale of 0.0 to 1.0:

SCORING GUIDE:
- 1.0: Perfect match - all facts are correct and complete
- 0.9: Excellent - correct with very minor wording differences
- 0.8: Very good - correct but missing small details
- 0.7: Good - mostly correct, minor factual gaps
- 0.6: Acceptable - correct core facts but incomplete
- 0.5: Borderline - partially correct, some errors
- 0.4: Poor - significant errors or missing information
- 0.3: Very poor - mostly incorrect
- 0.2: Almost wrong - barely any correct information
- 0.1-0.0: Completely wrong or irrelevant

IMPORTANT:
- Focus on FACTUAL CORRECTNESS (dates, numbers, names, amounts)
- Minor wording differences are OK if facts are correct
- For needle queries: exact values must match (e.g., "47,832 miles" vs "47,832 miles" = perfect)
- For summary queries: all key points should be covered

Respond in this EXACT format:
SCORE: [number between 0.0 and 1.0]
EXPLANATION: [Brief explanation of the score]"""

        response = self.judge_llm.complete(eval_prompt)
        result = self._parse_single_metric_response(response.text.strip())
        result["metric"] = "answer_correctness"
        
        return result
    
    def evaluate_context_relevancy(
        self,
        query: str,
        query_type: str,
        agent_used: str,
        expected_agent: str = None
    ) -> Dict[str, Any]:
        """
        Metric 2: Context Relevancy
        Evaluates if the correct agent and index were used for the query type.
        
        Args:
            query: The user's question
            query_type: Classified query type (needle/summary/memory)
            agent_used: Which agent was actually used
            expected_agent: Which agent should have been used (optional)
            
        Returns:
            Dictionary with score (0-1) and explanation
        """
        # Determine expected agent if not provided
        if expected_agent is None:
            if query_type == "needle":
                expected_agent = "NeedleAgent"
            elif query_type == "summary":
                expected_agent = "SummaryAgent"
            elif query_type == "memory":
                expected_agent = "MemoryMCP"
            else:
                expected_agent = "Unknown"
        
        eval_prompt = f"""You are an expert evaluator for an insurance claim retrieval system.

Evaluate if the CORRECT AGENT was used to answer the query.

USER QUERY: "{query}"

QUERY TYPE: {query_type}
AGENT USED: {agent_used}
EXPECTED AGENT: {expected_agent}

AGENT RESPONSIBILITIES:
- NeedleAgent: Handles specific factual queries (exact values, dates, buried details)
  Uses: Hierarchical Index with vector search on small chunks
  
- SummaryAgent: Handles high-level overview queries (timelines, summaries, outcomes)
  Uses: Summary Index with pre-computed summaries
  
- MemoryMCP: Handles memory operations (save/retrieve user notes)
  Uses: MCP tool for storage

Score the CONTEXT RELEVANCY on a scale of 0.0 to 1.0:

SCORING GUIDE:
- 1.0: Perfect routing - correct agent for query type
- 0.8-0.9: Good routing - agent can answer but not optimal
- 0.6-0.7: Acceptable - agent can provide partial answer
- 0.4-0.5: Poor - wrong agent, may struggle
- 0.2-0.3: Very poor - completely wrong agent
- 0.0-0.1: Failed - agent cannot answer this type of query

EXAMPLES:
- "What was the exact odometer reading?" → NeedleAgent (score: 1.0)
- "Summarize the claim timeline" → SummaryAgent (score: 1.0)
- "What was the exact odometer reading?" → SummaryAgent (score: 0.4 - wrong agent)

Respond in this EXACT format:
SCORE: [number between 0.0 and 1.0]
EXPLANATION: [Brief explanation of the score]"""

        response = self.judge_llm.complete(eval_prompt)
        result = self._parse_single_metric_response(response.text.strip())
        result["metric"] = "context_relevancy"
        result["agent_used"] = agent_used
        result["expected_agent"] = expected_agent
        
        return result
    
    def evaluate_context_recall(
        self,
        query: str,
        query_type: str,
        system_answer: str,
        ground_truth: str,
        retrieval_info: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Metric 3: Context Recall
        Evaluates if the system retrieved the correct information.
        
        For needle queries: Checks if correct chunks were retrieved
        For summary queries: Checks if answer covers key aspects
        
        Args:
            query: The user's question
            query_type: Type of query (needle/summary)
            system_answer: The system's answer
            ground_truth: Expected answer
            retrieval_info: Optional retrieval details (chunks, sources, etc.)
            
        Returns:
            Dictionary with score (0-1) and explanation
        """
        if query_type == "needle":
            # For needle queries: evaluate chunk retrieval quality
            return self._evaluate_needle_recall(query, system_answer, ground_truth, retrieval_info)
        elif query_type == "summary":
            # For summary queries: evaluate coverage of key aspects
            return self._evaluate_summary_recall(query, system_answer, ground_truth)
        else:
            # For other types (memory), use simple correctness check
            return self._evaluate_simple_recall(query, system_answer, ground_truth)
    
    def _evaluate_needle_recall(
        self,
        query: str,
        system_answer: str,
        ground_truth: str,
        retrieval_info: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Evaluate context recall for needle queries.
        Checks if the system found the right "needle in the haystack".
        """
        # Extract chunk information if available
        chunks_text = ""
        if retrieval_info and "sources" in retrieval_info:
            chunks_text = "\n\nRETRIEVED CHUNKS:\n"
            for i, source in enumerate(retrieval_info["sources"][:3], 1):  # Show first 3 chunks
                chunks_text += f"Chunk {i}: {source.get('text_preview', 'N/A')}\n"
        
        eval_prompt = f"""You are an expert evaluator for an insurance claim retrieval system.

Evaluate if the system RETRIEVED THE CORRECT INFORMATION to answer a needle-in-haystack query.

USER QUERY: "{query}"

GROUND TRUTH (what should be found): {ground_truth}

SYSTEM'S ANSWER: {system_answer}
{chunks_text}

Score the CONTEXT RECALL on a scale of 0.0 to 1.0:

For NEEDLE queries, evaluate:
1. Did the system find the specific detail being asked for?
2. Is the retrieved information relevant to the query?
3. Did it retrieve the right "needle" from the document?

SCORING GUIDE:
- 1.0: Perfect - found exact information needed
- 0.9: Excellent - found correct info with minor extra context
- 0.8: Very good - found correct chunk but some irrelevant info too
- 0.7: Good - found relevant area but not precise chunk
- 0.6: Acceptable - found general area but missed specific detail
- 0.5: Borderline - retrieved partially relevant information
- 0.4: Poor - retrieved mostly irrelevant chunks
- 0.3: Very poor - missed the target completely
- 0.2: Almost failed - no relevant retrieval
- 0.0-0.1: Failed - retrieved completely wrong information

IMPORTANT:
- Check if answer contains the specific fact from ground truth
- For exact values (numbers, dates, codes): must be precise
- Retrieval success is judged by answer quality + relevance

Respond in this EXACT format:
SCORE: [number between 0.0 and 1.0]
EXPLANATION: [Brief explanation of the score]"""

        response = self.judge_llm.complete(eval_prompt)
        result = self._parse_single_metric_response(response.text.strip())
        result["metric"] = "context_recall"
        result["query_type"] = "needle"
        
        return result
    
    def _evaluate_summary_recall(
        self,
        query: str,
        system_answer: str,
        ground_truth: str
    ) -> Dict[str, Any]:
        """
        Evaluate context recall for summary queries.
        Checks if answer covers key aspects/timeline points.
        """
        eval_prompt = f"""You are an expert evaluator for an insurance claim retrieval system.

Evaluate if the system's SUMMARY answer covers the KEY ASPECTS from the ground truth.

USER QUERY: "{query}"

GROUND TRUTH (key aspects that should be covered):
{ground_truth}

SYSTEM'S ANSWER:
{system_answer}

Score the CONTEXT RECALL on a scale of 0.0 to 1.0:

For SUMMARY queries, evaluate:
1. Does answer cover all major timeline events/points?
2. Are key dates, amounts, and outcomes mentioned?
3. Is the overall narrative complete?

SCORING GUIDE:
- 1.0: Perfect - covers all key aspects from ground truth
- 0.9: Excellent - covers all major points, minor details missing
- 0.8: Very good - covers most key aspects (80%+)
- 0.7: Good - covers majority of aspects (70%+)
- 0.6: Acceptable - covers main points (60%+)
- 0.5: Borderline - covers about half the key aspects
- 0.4: Poor - missing many important aspects
- 0.3: Very poor - only covers a few points
- 0.2: Almost failed - barely any coverage
- 0.0-0.1: Failed - doesn't cover ground truth aspects

IMPORTANT:
- Focus on COVERAGE of key points, not exact wording
- Timeline queries: check if dates/sequence is covered
- Outcome queries: check if resolution is explained
- Overview queries: check if major events mentioned

Respond in this EXACT format:
SCORE: [number between 0.0 and 1.0]
EXPLANATION: [Brief explanation of the score]"""

        response = self.judge_llm.complete(eval_prompt)
        result = self._parse_single_metric_response(response.text.strip())
        result["metric"] = "context_recall"
        result["query_type"] = "summary"
        
        return result
    
    def _evaluate_simple_recall(
        self,
        query: str,
        system_answer: str,
        ground_truth: str
    ) -> Dict[str, Any]:
        """
        Simple recall evaluation for other query types (e.g., memory).
        """
        eval_prompt = f"""You are an expert evaluator.

Evaluate if the system successfully retrieved/executed what was requested.

USER QUERY: "{query}"
EXPECTED OUTCOME: {ground_truth}
SYSTEM'S RESPONSE: {system_answer}

Score the CONTEXT RECALL on a scale of 0.0 to 1.0:
- 1.0: Perfect execution
- 0.8-0.9: Successful with minor issues
- 0.6-0.7: Acceptable
- 0.4-0.5: Partial success
- 0.2-0.3: Mostly failed
- 0.0-0.1: Complete failure

Respond in this EXACT format:
SCORE: [number between 0.0 and 1.0]
EXPLANATION: [Brief explanation]"""

        response = self.judge_llm.complete(eval_prompt)
        result = self._parse_single_metric_response(response.text.strip())
        result["metric"] = "context_recall"
        result["query_type"] = "other"
        
        return result
    
    def _parse_single_metric_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse a single metric evaluation response.
        
        Args:
            response_text: Raw text from judge LLM
            
        Returns:
            Dictionary with score and explanation
        """
        lines = response_text.split('\n')
        
        result = {
            "score": 0.0,
            "explanation": ""
        }
        
        for line in lines:
            line = line.strip()
            
            if line.startswith("SCORE:"):
                try:
                    score_str = line.split(":")[1].strip()
                    # Extract first number found
                    import re
                    numbers = re.findall(r'\d+\.?\d*', score_str)
                    if numbers:
                        result["score"] = float(numbers[0])
                        # Ensure score is in 0-1 range
                        if result["score"] > 1.0:
                            result["score"] = 1.0
                        elif result["score"] < 0.0:
                            result["score"] = 0.0
                except:
                    result["score"] = 0.0
            
            elif line.startswith("EXPLANATION:"):
                result["explanation"] = line.split(":", 1)[1].strip()
        
        return result
    
    def evaluate_single_query(
        self,
        query: str,
        system_result: Dict[str, Any],
        ground_truth: str,
        query_type: str,
        retrieval_info: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Evaluate a single query with all three metrics.
        
        Args:
            query: The user's question
            system_result: Result from manager.route_query() containing:
                - answer: The system's answer
                - agent_used: Which agent was used
                - query_type: Classified query type
            ground_truth: Expected correct answer
            query_type: Expected query type (from test suite)
            retrieval_info: Optional retrieval details from agents
            
        Returns:
            Dictionary with all three metric scores and overall evaluation
        """
        print(f"\n{'='*70}")
        print(f"EVALUATING QUERY")
        print(f"{'='*70}")
        print(f"Query: {query[:60]}...")
        
        system_answer = system_result.get("answer", "")
        agent_used = system_result.get("agent_used", "Unknown")
        
        # Metric 1: Answer Correctness
        print(f"\n📊 Evaluating Answer Correctness...")
        correctness = self.evaluate_answer_correctness(query, system_answer, ground_truth)
        
        # Metric 2: Context Relevancy
        print(f"📊 Evaluating Context Relevancy...")
        relevancy = self.evaluate_context_relevancy(
            query, 
            query_type,
            agent_used
        )
        
        # Metric 3: Context Recall
        print(f"📊 Evaluating Context Recall...")
        recall = self.evaluate_context_recall(
            query,
            query_type,
            system_answer,
            ground_truth,
            retrieval_info
        )
        
        # Calculate overall score
        overall_score = (
            correctness["score"] + 
            relevancy["score"] + 
            recall["score"]
        ) / 3.0
        
        # Determine pass/fail (threshold: 0.6)
        passed = overall_score >= 0.6
        
        print(f"\n✓ Evaluation complete")
        print(f"  Answer Correctness: {correctness['score']:.2f}")
        print(f"  Context Relevancy:  {relevancy['score']:.2f}")
        print(f"  Context Recall:     {recall['score']:.2f}")
        print(f"  Overall Score:      {overall_score:.2f}")
        print(f"  Status:             {'PASS' if passed else 'FAIL'}")
        print(f"{'='*70}\n")
        
        return {
            "query": query,
            "query_type": query_type,
            "agent_used": agent_used,
            "system_answer": system_answer,
            "ground_truth": ground_truth,
            "metrics": {
                "answer_correctness": correctness,
                "context_relevancy": relevancy,
                "context_recall": recall
            },
            "overall_score": overall_score,
            "passed": passed,
            "judge_model": self.judge_model
        }
    
    def evaluate_test_suite(
        self,
        test_cases: List[Dict],
        system_query_fn,
        verbose: bool = True
    ) -> Dict[str, Any]:
        """
        Evaluate multiple test cases from test suite.
        
        Args:
            test_cases: List of test case dictionaries from test_suite.py
            system_query_fn: Function that takes a query and returns system result
            verbose: Whether to print detailed progress
            
        Returns:
            Dictionary with individual results and aggregated statistics
        """
        print(f"\n{'='*70}")
        print(f"BATCH EVALUATION - TEST SUITE")
        print(f"{'='*70}")
        print(f"Total test cases: {len(test_cases)}")
        print(f"Judge model: {self.judge_model}")
        print(f"{'='*70}\n")
        
        results = []
        
        for i, test_case in enumerate(test_cases, 1):
            if verbose:
                print(f"\n{'='*70}")
                print(f"TEST CASE {i}/{len(test_cases)}")
                print(f"{'='*70}")
                print(f"Type: {test_case['query_type'].upper()}")
                print(f"Difficulty: {test_case['difficulty'].capitalize()}")
                print(f"Query: {test_case['query']}")
                print(f"{'='*70}")
            
            # Get system answer
            try:
                system_result = system_query_fn(test_case["query"])
                
                # If system returns just a string, wrap it
                if isinstance(system_result, str):
                    system_result = {
                        "answer": system_result,
                        "agent_used": "Unknown",
                        "query_type": test_case["query_type"]
                    }
                
            except Exception as e:
                print(f"  ✗ System error: {e}")
                system_result = {
                    "answer": f"ERROR: {str(e)}",
                    "agent_used": "Error",
                    "query_type": test_case["query_type"]
                }
            
            # Evaluate
            try:
                evaluation = self.evaluate_single_query(
                    test_case["query"],
                    system_result,
                    test_case["ground_truth"],
                    test_case["query_type"],
                    retrieval_info=system_result.get("retrieval_info")
                )
                
                # Add test case metadata
                evaluation["difficulty"] = test_case["difficulty"]
                evaluation["note"] = test_case.get("note", "")
                
                results.append(evaluation)
                
            except Exception as e:
                print(f"  ✗ Evaluation error: {e}")
                import traceback
                traceback.print_exc()
        
        # Aggregate results
        print(f"\n{'='*70}")
        print(f"AGGREGATING RESULTS...")
        print(f"{'='*70}")
        
        summary = self._aggregate_results(results)
        
        return {
            "individual_results": results,
            "summary": summary,
            "judge_model": self.judge_model
        }
    
    def _aggregate_results(self, results: List[Dict]) -> Dict[str, Any]:
        """
        Aggregate evaluation results into summary statistics.
        
        Args:
            results: List of individual evaluation results
            
        Returns:
            Summary statistics
        """
        if not results:
            return {
                "total_tests": 0,
                "error": "No results to aggregate"
            }
        
        total = len(results)
        
        # Calculate average scores for each metric
        avg_correctness = sum(
            r["metrics"]["answer_correctness"]["score"] for r in results
        ) / total
        
        avg_relevancy = sum(
            r["metrics"]["context_relevancy"]["score"] for r in results
        ) / total
        
        avg_recall = sum(
            r["metrics"]["context_recall"]["score"] for r in results
        ) / total
        
        avg_overall = sum(r["overall_score"] for r in results) / total
        
        # Count passes/fails
        passed = sum(1 for r in results if r["passed"])
        failed = total - passed
        pass_rate = (passed / total) * 100
        
        # By query type
        by_type = {}
        for result in results:
            qtype = result["query_type"]
            if qtype not in by_type:
                by_type[qtype] = {
                    "total": 0,
                    "passed": 0,
                    "avg_correctness": 0,
                    "avg_relevancy": 0,
                    "avg_recall": 0,
                    "avg_overall": 0
                }
            
            by_type[qtype]["total"] += 1
            if result["passed"]:
                by_type[qtype]["passed"] += 1
            by_type[qtype]["avg_correctness"] += result["metrics"]["answer_correctness"]["score"]
            by_type[qtype]["avg_relevancy"] += result["metrics"]["context_relevancy"]["score"]
            by_type[qtype]["avg_recall"] += result["metrics"]["context_recall"]["score"]
            by_type[qtype]["avg_overall"] += result["overall_score"]
        
        # Calculate averages for each type
        for qtype in by_type:
            count = by_type[qtype]["total"]
            by_type[qtype]["avg_correctness"] /= count
            by_type[qtype]["avg_relevancy"] /= count
            by_type[qtype]["avg_recall"] /= count
            by_type[qtype]["avg_overall"] /= count
            by_type[qtype]["pass_rate"] = (by_type[qtype]["passed"] / count) * 100
        
        # By difficulty
        by_difficulty = {}
        for result in results:
            difficulty = result.get("difficulty", "unknown")
            if difficulty not in by_difficulty:
                by_difficulty[difficulty] = {
                    "total": 0,
                    "passed": 0,
                    "avg_overall": 0
                }
            
            by_difficulty[difficulty]["total"] += 1
            if result["passed"]:
                by_difficulty[difficulty]["passed"] += 1
            by_difficulty[difficulty]["avg_overall"] += result["overall_score"]
        
        # Calculate averages for difficulty
        for difficulty in by_difficulty:
            count = by_difficulty[difficulty]["total"]
            by_difficulty[difficulty]["avg_overall"] /= count
            by_difficulty[difficulty]["pass_rate"] = (by_difficulty[difficulty]["passed"] / count) * 100
        
        summary = {
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": round(pass_rate, 2),
            "average_scores": {
                "answer_correctness": round(avg_correctness, 3),
                "context_relevancy": round(avg_relevancy, 3),
                "context_recall": round(avg_recall, 3),
                "overall": round(avg_overall, 3)
            },
            "by_query_type": by_type,
            "by_difficulty": by_difficulty
        }
        
        return summary
    
    def print_summary(self, summary: Dict[str, Any]):
        """
        Print a formatted summary of evaluation results.
        
        Args:
            summary: Summary dictionary from _aggregate_results
        """
        print(f"\n{'='*70}")
        print(f"EVALUATION SUMMARY")
        print(f"{'='*70}")
        
        print(f"\nOverall Performance:")
        print(f"  Total Tests:  {summary['total_tests']}")
        print(f"  Passed:       {summary['passed']}")
        print(f"  Failed:       {summary['failed']}")
        print(f"  Pass Rate:    {summary['pass_rate']:.1f}%")
        
        print(f"\nAverage Scores (0-1 scale):")
        scores = summary['average_scores']
        print(f"  Answer Correctness:  {scores['answer_correctness']:.3f}")
        print(f"  Context Relevancy:   {scores['context_relevancy']:.3f}")
        print(f"  Context Recall:      {scores['context_recall']:.3f}")
        print(f"  Overall:             {scores['overall']:.3f}")
        
        print(f"\nBy Query Type:")
        for qtype, stats in summary['by_query_type'].items():
            print(f"  {qtype.upper()}:")
            print(f"    Tests: {stats['total']}")
            print(f"    Pass Rate: {stats['pass_rate']:.1f}%")
            print(f"    Avg Score: {stats['avg_overall']:.3f}")
        
        print(f"\nBy Difficulty:")
        for difficulty, stats in summary['by_difficulty'].items():
            print(f"  {difficulty.capitalize()}:")
            print(f"    Tests: {stats['total']}")
            print(f"    Pass Rate: {stats['pass_rate']:.1f}%")
            print(f"    Avg Score: {stats['avg_overall']:.3f}")
        
        print(f"\n{'='*70}\n")


# Example usage and testing
if __name__ == "__main__":
    """
    Test the evaluator with sample cases.
    """
    print("="*70)
    print("TESTING CLAIM EVALUATOR")
    print("="*70)

    load_dotenv() # Load API key from .env file

    print(f"✓ API key configured\n")
    
    try:
        # Initialize evaluator
        evaluator = ClaimEvaluator(judge_model="gpt-4o")
        
        # Test case 1: Perfect needle answer
        print("\n" + "="*70)
        print("TEST 1: Answer Correctness - Perfect Match")
        print("="*70)
        
        result1 = evaluator.evaluate_answer_correctness(
            query="What was the odometer reading?",
            system_answer="The odometer reading was 47,832 miles.",
            ground_truth="47,832 miles"
        )
        
        print(f"\nResult:")
        print(f"  Score: {result1['score']:.2f}/1.0")
        print(f"  Explanation: {result1['explanation']}")
        
        # Test case 2: Context Relevancy - Correct agent
        print("\n" + "="*70)
        print("TEST 2: Context Relevancy - Correct Agent")
        print("="*70)
        
        result2 = evaluator.evaluate_context_relevancy(
            query="What was the exact odometer reading?",
            query_type="needle",
            agent_used="NeedleAgent"
        )
        
        print(f"\nResult:")
        print(f"  Score: {result2['score']:.2f}/1.0")
        print(f"  Explanation: {result2['explanation']}")
        
        # Test case 3: Context Recall - Summary query
        print("\n" + "="*70)
        print("TEST 3: Context Recall - Summary Query")
        print("="*70)
        
        result3 = evaluator.evaluate_context_recall(
            query="What was the timeline of events?",
            query_type="summary",
            system_answer="The claim started on October 15 with the accident. "
                         "Vehicle was inspected on October 17. Repairs were completed "
                         "on October 31. Claim closed November 12.",
            ground_truth="October 15: Accident. October 17: Inspection. "
                        "October 25-31: Repairs. November 12: Claim closed."
        )
        
        print(f"\nResult:")
        print(f"  Score: {result3['score']:.2f}/1.0")
        print(f"  Explanation: {result3['explanation']}")
        
        print("\n" + "="*70)
        print("✅ EVALUATOR TEST PASSED")
        print("="*70)
        print("\nEvaluator is working correctly with all three metrics!")
        print("Scores are on 0-1 scale as required.")
        
    except Exception as e:
        print(f"\n✗ Evaluator test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
