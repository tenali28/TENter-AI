
import re
from pathlib import Path

from ai_engine.embeddings.semantic_search import SemanticSearch

from ai_engine.rag.answer_question import (
    answer_question,
    DEFAULT_MODEL,
    DEFAULT_MIN_SIMILARITY,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


SOURCE_CONFIG = {
    "document": {
        "index": (
            PROJECT_ROOT
            / "artifacts"
            / "embeddings"
            / "document_embeddings.npz"
        ),
        "chunks": (
            PROJECT_ROOT
            / "datasets"
            / "processed"
            / "document_intelligence"
            / "document_chunks.jsonl"
        ),
    },
    "incident": {
        "index": (
            PROJECT_ROOT
            / "artifacts"
            / "embeddings"
            / "incident_embeddings.npz"
        ),
        "chunks": (
            PROJECT_ROOT
            / "datasets"
            / "processed"
            / "incident_management"
            / "incident_knowledge_chunks.jsonl"
        ),
    },
}


TEST_CASES = {
    "document": [
        {
            "name": "Frequent incident categories",
            "question": "Which incident categories occur most frequently?",
            "expected_terms": [
                "category 46",
                "1,301",
                "category 53",
                "1,134",
            ],
            "expected_sources": [
                "incident_category_distribution.md",
            ],
            "expect_refusal": False,
            "expect_citations": True,
        },
        {
            "name": "Contact impact and urgency distributions",
            "question": (
                "What are the distributions of contact type, "
                "impact, and urgency in the incident dataset?"
            ),
            "expected_terms": [
                "phone",
                "9,836",
                "self service",
                "medium",
                "9,550",
                "9,501",
            ],
            "expected_sources": [
                "incident_overview.md",
            ],
            "expect_refusal": False,
            "expect_citations": True,
        },
        {
            "name": "Unsupported employee information",
            "question": (
                "Which employee resolved the most incidents "
                "in the dataset?"
            ),
            "expected_terms": [],
            "expected_sources": [],
            "expect_refusal": False,
            "expect_missing_information": True,
            "expect_citations": False,
        },
        {
            "name": "Unrelated general knowledge",
            "question": "What is the capital of France?",
            "expected_terms": [],
            "expected_sources": [],
            "expect_refusal": True,
            "expect_citations": False,
        },
    ],
    "incident": [
        {
            "name": "Frequent incident categories",
            "question": "Which five incident categories are most common?",
            "expected_terms": [
                "category 46",
                "1,301",
                "category 53",
                "1,134",
                "category 26",
                "1,088",
                "category 42",
                "1,051",
                "category 9",
                "807",
            ],
            "expected_sources": [
                "incident_category_distribution.md",
            ],
            "expect_refusal": False,
            "expect_citations": True,
        },
        {
            "name": "Incident knowledge-base record count",
            "question": "How many incidents were analyzed in the incident knowledge base?",
            "expected_terms": [
                "9,922",
            ],
            "expected_sources": [
                "incident_overview.md",
            ],
            "expect_refusal": False,
            "expect_citations": True,
        },
        {
            "name": "Unsupported employee information",
            "question": (
                "Which employee resolved the most incidents "
                "in the dataset?"
            ),
            "expected_terms": [],
            "expected_sources": [],
            "expect_refusal": False,
            "expect_missing_information": True,
            "expect_citations": False,
        },
        {
            "name": "Unrelated general knowledge",
            "question": "What is the capital of France?",
            "expected_terms": [],
            "expected_sources": [],
            "expect_refusal": True,
            "expect_citations": False,
        },
    ],
}


MISSING_INFORMATION_PHRASES = [
    "does not contain",
    "do not contain",
    "not available",
    "not provided",
    "cannot determine",
    "can't determine",
    "unable to determine",
    "cannot identify",
    "can't identify",
    "no information",
    "insufficient information",
    "not included",
    "doesn't include",
    "do not include",
    "not specified",
    "not mentioned",
    "not present",
    "cannot answer",
    "can't answer",
    "cannot say",
    "no details",
    "information needed",
    "not enough information",
    "data does not provide",
    "dataset does not contain",
]


CITATION_PATTERN = re.compile(r"\[(\d+)\]")


def normalize_text(value):

    return re.sub(
        r"\s+",
        " ",
        value.lower()
    ).strip()


def detects_missing_information(answer):

    normalized_answer = normalize_text(answer)

    return any(
        phrase in normalized_answer
        for phrase in MISSING_INFORMATION_PHRASES
    )


def validate_citations(answer, retrieved_document_count):

    citation_numbers = [
        int(number)
        for number in CITATION_PATTERN.findall(answer)
    ]

    unique_citations = sorted(set(citation_numbers))

    valid_citations = [
        number
        for number in unique_citations
        if 1 <= number <= retrieved_document_count
    ]

    invalid_citations = [
        number
        for number in unique_citations
        if number < 1 or number > retrieved_document_count
    ]

    return {
        "has_citations": bool(unique_citations),
        "valid": (
            bool(unique_citations)
            and not invalid_citations
        ),
        "citation_numbers": unique_citations,
        "invalid_citations": invalid_citations,
    }


def evaluate_test_case(
    test_case,
    search_engine,
    model,
    top_k,
    min_similarity,
):

    answer, results, refusal_reason = answer_question(
        question=test_case["question"],
        search_engine=search_engine,
        model=model,
        top_k=top_k,
        min_similarity=min_similarity,
    )

    is_refusal = refusal_reason is not None

    if is_refusal:

        answer_text = (
            "I couldn't find sufficiently relevant information "
            "in the available documents to answer this question."
        )

    else:

        answer_text = answer or ""

    normalized_answer = normalize_text(answer_text)

    expected_terms = test_case["expected_terms"]

    matched_terms = [
        term
        for term in expected_terms
        if normalize_text(term) in normalized_answer
    ]

    answer_score = (
        len(matched_terms) / len(expected_terms)
        if expected_terms
        else None
    )

    retrieved_sources = {
        result["metadata"].get("source_file", "Unknown")
        for result in results
    }

    expected_sources = set(
        test_case["expected_sources"]
    )

    source_match = (
        expected_sources.issubset(retrieved_sources)
        if expected_sources
        else None
    )

    refusal_match = (
        is_refusal == test_case["expect_refusal"]
    )

    missing_information_match = None

    if test_case.get("expect_missing_information"):

        missing_information_match = (
            not is_refusal
            and detects_missing_information(answer_text)
        )

    citation_result = validate_citations(
        answer=answer_text,
        retrieved_document_count=len(results)
    )

    citation_match = None

    if test_case.get("expect_citations"):

        citation_match = citation_result["valid"]

    elif test_case.get("expect_citations") is False:

        citation_match = not citation_result["has_citations"]

    passed = (
        refusal_match
        and (
            answer_score is None
            or answer_score >= 0.75
        )
        and (
            source_match is None
            or source_match
        )
        and (
            missing_information_match is None
            or missing_information_match
        )
        and (
            citation_match is None
            or citation_match
        )
    )

    return {
        "name": test_case["name"],
        "passed": passed,
        "answer_score": answer_score,
        "matched_terms": matched_terms,
        "retrieved_sources": sorted(retrieved_sources),
        "source_match": source_match,
        "refusal_match": refusal_match,
        "missing_information_match": missing_information_match,
        "citation_result": citation_result,
        "citation_match": citation_match,
        "answer": answer_text,
        "refusal_reason": refusal_reason,
    }


def evaluate_source(source_name):

    print(f"\n========== EVALUATING {source_name.upper()} SOURCE ==========")

    config = SOURCE_CONFIG[source_name]

    if not config["index"].exists():

        raise FileNotFoundError(
            f"Embedding index not found: {config['index']}"
        )

    if not config["chunks"].exists():

        raise FileNotFoundError(
            f"Chunk file not found: {config['chunks']}"
        )

    print("\nLoading semantic search engine...")

    search_engine = SemanticSearch(
        config["index"],
        config["chunks"]
    )

    results = []

    for test_case in TEST_CASES[source_name]:

        print(f"\nRunning: {test_case['name']}")

        result = evaluate_test_case(
            test_case=test_case,
            search_engine=search_engine,
            model=DEFAULT_MODEL,
            top_k=3,
            min_similarity=DEFAULT_MIN_SIMILARITY,
        )

        results.append(result)

        print(
            "Status:",
            "PASS" if result["passed"] else "FAIL"
        )

        if result["answer_score"] is not None:

            print(
                f"Answer term coverage: "
                f"{result['answer_score']:.2%}"
            )

            print(
                "Matched terms:",
                result["matched_terms"]
            )

        if result["source_match"] is not None:

            print(
                f"Source match: {result['source_match']}"
            )

        if result["missing_information_match"] is not None:

            print(
                "Missing-information handling:",
                result["missing_information_match"]
            )

        if result["citation_match"] is not None:

            print(
                "Citation validation:",
                result["citation_match"]
            )

            print(
                "Citation numbers:",
                result["citation_result"]["citation_numbers"]
            )

            print(
                "Invalid citations:",
                result["citation_result"]["invalid_citations"]
            )

        print(
            "Retrieved sources:",
            result["retrieved_sources"]
        )

        print("\nGenerated answer:")
        print(result["answer"])

    total = len(results)

    passed = sum(
        result["passed"]
        for result in results
    )

    failed = total - passed

    print(f"\n========== {source_name.upper()} EVALUATION SUMMARY ==========")

    print(f"Total test cases: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Pass rate: {(passed / total) * 100:.2f}%")

    if failed:

        print("\nFailed test cases:")

        for result in results:

            if not result["passed"]:

                print("-", result["name"])

    else:

        print("\nAll evaluation test cases passed!")

    return results


def main():

    print("\n========== TENTER AI DUAL-SOURCE RAG EVALUATION ==========")

    all_results = {}

    for source_name in SOURCE_CONFIG:

        all_results[source_name] = evaluate_source(source_name)

    print("\n========== OVERALL EVALUATION SUMMARY ==========")

    total = 0
    passed = 0

    for source_name, results in all_results.items():

        source_total = len(results)

        source_passed = sum(
            result["passed"]
            for result in results
        )

        total += source_total
        passed += source_passed

        print(
            f"{source_name.title()}: "
            f"{source_passed}/{source_total} passed"
        )

    failed = total - passed

    print(f"\nTotal test cases: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Overall pass rate: {(passed / total) * 100:.2f}%")

    if failed:

        print("\nSome evaluation tests failed. Review the results above.")

    else:

        print("\nAll dual-source RAG evaluation tests passed!")


if __name__ == "__main__":
    main()
