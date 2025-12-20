"""
Test Suite for Insurance Claim Retrieval System
================================================
Contains test cases with ground truth answers for evaluating system performance.

Test Categories:
----------------
1. NEEDLE queries: Specific factual details (odometer, paint code, addresses, etc.)
   - Includes 2 BONUS queries testing table extraction feature
2. SUMMARY queries: High-level overviews, timelines, outcomes
3. MEMORY queries: Store/retrieve operations via MCP

Each test case includes:
- query: The user's question
- ground_truth: Expected correct answer
- query_type: Category (needle/summary/memory)
- difficulty: Easy/Medium/Hard
"""

# Needle Queries - Specific factual details from the document
NEEDLE_TEST_CASES = [
    {
        "query": "What was the exact odometer reading?",
        "ground_truth": "47,832 miles",
        "query_type": "needle",
        "difficulty": "easy",
        "note": "Direct fact from Oct 17 inspection notes"
    },
    {
        "query": "What paint code was used for the repairs?",
        "ground_truth": "NH-731P (Crystal Black Pearl)",
        "query_type": "needle",
        "difficulty": "medium",
        "note": "Buried in Oct 21 repair estimate"
    },
    {
        "query": "What is the witness David Thompson's address?",
        "ground_truth": "892 Pine Street, Springfield, IL 62704",
        "query_type": "needle",
        "difficulty": "medium",
        "note": "Hidden in Oct 20 email correspondence"
    },
    {
        "query": "What was the patient's resting heart rate during physical therapy?",
        "ground_truth": "68 BPM",
        "query_type": "needle",
        "difficulty": "hard",
        "note": "Buried in Oct 28 PT progress notes"
    },
    {
        "query": "What was the subrogation recovery amount?",
        "ground_truth": "$10,112.63",
        "query_type": "needle",
        "difficulty": "medium",
        "note": "Detailed in Nov 8 subrogation settlement"
    },
    # BONUS: Table-specific queries (testing table extraction feature)
    {
        "query": "What type of insurance coverage did the policy include?",
        "ground_truth": "Full Coverage (Collision, Comprehensive, Liability)",
        "query_type": "needle",
        "difficulty": "medium",
        "note": "Table data from page 1 - Insured Vehicle Information (BONUS)"
    },
    {
        "query": "What was the license plate of the insured vehicle?",
        "ground_truth": "IL ABC-1234",
        "query_type": "needle",
        "difficulty": "easy",
        "note": "Table data from page 1 - Insured Vehicle Information (BONUS)"
    },
]

# Summary Queries - High-level overviews and timelines
SUMMARY_TEST_CASES = [
    {
        "query": "Summarize this insurance claim",
        "ground_truth": "Auto insurance claim for collision on October 15, 2024 involving Jennifer Martinez. "
                       "Third-party liability. Vehicle repairs cost $8,847.63, medical treatment $2,847.50, "
                       "rental car $765. Total claim $12,460.13. Full subrogation recovery achieved. "
                       "Claim closed November 12, 2024.",
        "query_type": "summary",
        "difficulty": "easy",
        "note": "Overall claim summary"
    },
    {
        "query": "What was the timeline of major events?",
        "ground_truth": "October 15: Accident occurred, claim filed. "
                       "October 17: Vehicle inspected. "
                       "October 21: Repairs authorized. "
                       "October 25: Repairs began. "
                       "October 31: Repairs completed. "
                       "November 1: Vehicle returned to insured. "
                       "November 8: Subrogation successful. "
                       "November 12: Claim closed.",
        "query_type": "summary",
        "difficulty": "medium",
        "note": "Timeline overview"
    },
    {
        "query": "What was the final outcome of the claim?",
        "ground_truth": "Claim was successfully closed with full payment of $12,460.13. "
                       "Complete subrogation recovery from third-party insurer (State Farm). "
                       "Insured's $500 deductible was refunded. No net cost to the insurance company.",
        "query_type": "summary",
        "difficulty": "easy",
        "note": "Final resolution and outcome"
    },
    {
        "query": "Who were the main parties involved in this claim?",
        "ground_truth": "Insured: Jennifer Martinez. At-fault driver: Michael Johnson. "
                       "Adjuster: Robert Chen. Third-party insurer: State Farm (adjuster Lisa Wang). "
                       "Witness: David Thompson. Medical provider: Dr. Patricia Nguyen.",
        "query_type": "summary",
        "difficulty": "medium",
        "note": "Key entities and people"
    },
    {
        "query": "Explain what led to the claim and how it was handled",
        "ground_truth": "The claim originated from a side-impact collision on October 15, 2024, when "
                       "Michael Johnson (third-party driver) failed to stop at a stop sign and struck "
                       "Jennifer Martinez's vehicle at the intersection of Maple Street and Oak Avenue. "
                       "Martinez had the right of way while making a left turn. Johnson was cited for "
                       "failure to yield (IL Traffic Code 625 ILCS 5/11-904). The claim was handled through: "
                       "immediate filing via mobile app, vehicle inspection (Oct 17), repair authorization (Oct 21), "
                       "repairs completed (Oct 31), medical treatment coordination (8 PT sessions), and successful "
                       "subrogation recovery from State Farm. Total claim value $12,460.13 was fully recovered. "
                       "Claim closed November 12, 2024 with excellent quality rating.",
        "query_type": "summary",
        "difficulty": "medium",
        "note": "Narrative of claim origin and handling process"
    },
]

# Memory Queries - MCP tool operations
MEMORY_TEST_CASES = [
#    {
#        "query": "Remember this claim as high-priority",
#        "ground_truth": "✓ Noted! I've saved: 'high-priority'",
#        "query_type": "memory",
#        "difficulty": "easy",
#        "note": "Store operation - should save to memory"
#    },
#    {
#        "query": "Mark this claim for follow-up on the deductible refund",
#        "ground_truth": "✓ Noted! I've saved: 'follow-up on the deductible refund'",
#        "query_type": "memory",
#        "difficulty": "easy",
#        "note": "Store operation with specific detail"
#    },
#    {
#        "query": "What did I save about this claim?",
#        "ground_truth": "Here are your saved notes",  # Partial match - should contain saved notes
#        "query_type": "memory",
#        "difficulty": "medium",
#        "note": "Retrieve operation - should return previously stored notes"
#    },
]

# Combine all test cases
ALL_TEST_CASES = NEEDLE_TEST_CASES + SUMMARY_TEST_CASES + MEMORY_TEST_CASES


def get_test_cases(query_type=None, difficulty=None):
    """
    Get filtered test cases.
    
    Args:
        query_type: Filter by type (needle/summary/memory) or None for all
        difficulty: Filter by difficulty (easy/medium/hard) or None for all
        
    Returns:
        List of matching test cases
    """
    cases = ALL_TEST_CASES
    
    if query_type:
        cases = [c for c in cases if c["query_type"] == query_type]
    
    if difficulty:
        cases = [c for c in cases if c["difficulty"] == difficulty]
    
    return cases


def print_test_summary():
    """
    Print summary of test cases.
    """
    print("="*70)
    print("TEST SUITE SUMMARY")
    print("="*70)
    
    print(f"\nTotal test cases: {len(ALL_TEST_CASES)}")
    
    # By type
    print(f"\nBy type:")
    print(f"  Needle queries: {len(NEEDLE_TEST_CASES)}")
    print(f"  Summary queries: {len(SUMMARY_TEST_CASES)}")
    print(f"  Memory queries: {len(MEMORY_TEST_CASES)}")
    
    # By difficulty
    easy = len([c for c in ALL_TEST_CASES if c["difficulty"] == "easy"])
    medium = len([c for c in ALL_TEST_CASES if c["difficulty"] == "medium"])
    hard = len([c for c in ALL_TEST_CASES if c["difficulty"] == "hard"])
    
    print(f"\nBy difficulty:")
    print(f"  Easy: {easy}")
    print(f"  Medium: {medium}")
    print(f"  Hard: {hard}")
    
    # Sample queries
    print(f"\nSample queries:")
    for i, case in enumerate(ALL_TEST_CASES[:5], 1):
        print(f"  {i}. [{case['query_type'].upper()}] {case['query']}")


# Example usage
if __name__ == "__main__":
    print_test_summary()
    
    print("\n" + "="*70)
    print("DETAILED TEST CASES")
    print("="*70)
    
    for i, test in enumerate(ALL_TEST_CASES, 1):
        print(f"\n[Test {i}]")
        print(f"Type: {test['query_type'].upper()}")
        print(f"Difficulty: {test['difficulty'].capitalize()}")
        print(f"Query: {test['query']}")
        print(f"Ground Truth: {test['ground_truth'][:100]}...")
        print(f"Note: {test['note']}")
