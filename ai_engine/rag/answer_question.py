import argparse
import json
import re
import urllib.error
import urllib.request

from pathlib import Path

from ai_engine.embeddings.semantic_search import SemanticSearch
from backend.core.config import settings


PROJECT_ROOT = Path(__file__).resolve().parents[2]

ASSETS_DIR = PROJECT_ROOT / "deployment_assets"

DEFAULT_MODEL = settings.CLOUDFLARE_AI_MODEL
DEFAULT_MIN_SIMILARITY = 0.30

CLOUDFLARE_API_URL = (
    "https://api.cloudflare.com/client/v4/accounts/"
    "{account_id}/ai/run/{model}"
)

SOURCES = {
    "document": {
        "index": (
            ASSETS_DIR
            / "embeddings"
            / "document_embeddings.npz"
        ),
        "chunks": (
            ASSETS_DIR
            / "chunks"
            / "document_chunks.jsonl"
        ),
    },
    "incident": {
        "index": (
            ASSETS_DIR
            / "embeddings"
            / "incident_embeddings.npz"
        ),
        "chunks": (
            ASSETS_DIR
            / "chunks"
            / "incident_knowledge_chunks.jsonl"
        ),
    },
}

CITATION_PATTERN = re.compile(r"\[(\d+)\]")


def build_context(results):

    context_parts = []

    for index, result in enumerate(results, start=1):

        metadata = result["metadata"]

        context_parts.append(
            f"""
DOCUMENT [{index}]
Source filename: {metadata.get('source_file', 'Unknown')}

Content:
{result['text']}
"""
        )

    return "\n".join(context_parts)


def build_prompt(question, results):

    context = build_context(results)

    return f"""
You are TENter AI, an enterprise intelligence assistant.

Answer the user's question using ONLY the provided document context.

STRICT ANSWERING RULES:

1. Use only facts explicitly supported by the document context.
2. Never use general knowledge to fill missing information.
3. If the context does not contain the answer, clearly say so.
4. Never invent facts, names, numbers, or technologies.
5. Answer every part of a multi-part question.
6. Preserve numerical values exactly as written in the source.
7. Keep every category paired with its correct incident count
   and percentage. Never rearrange or guess table values.
8. For questions asking which categories occur most frequently:
   - Report ONLY the top five categories, ranked by incident count.
   - Include each category's exact count and percentage.
   - Do not list all remaining categories.
9. For questions asking for a complete distribution, include all
   values from the relevant table.
10. Every factual paragraph or factual list must end with a citation.
11. Cite the supporting document using its exact number, such as [1].
12. Never invent citation numbers.
13. Do not cite documents that do not support the claim.
14. Use clear, professional language.
15. If the answer is unavailable in the documents, state that clearly
    without adding citations.

CITATION EXAMPLE:
Category 46 recorded 1,301 incidents (13.11%). [1]

DOCUMENT CONTEXT:
{context}

USER QUESTION:
{question}

ANSWER:
"""


def build_citation_repair_prompt(question, results, answer):

    context = build_context(results)

    return f"""
You are correcting the citations in a TENter AI answer.

Preserve the original answer's facts, numerical values, and meaning.

Your task:
1. Add citations to every factual paragraph or factual list.
2. Use only citation numbers belonging to the supplied documents.
3. Do not invent facts, numbers, categories, or percentages.
4. Do not change correct numerical values.
5. Do not add unsupported claims.
6. Return only the corrected answer.
7. If a factual claim is supported by DOCUMENT [1], cite it as [1].

USER QUESTION:
{question}

DOCUMENT CONTEXT:
{context}

ORIGINAL ANSWER:
{answer}

CORRECTED ANSWER:
"""


def has_valid_citations(answer, document_count):

    citations = [
        int(number)
        for number in CITATION_PATTERN.findall(answer)
    ]

    if not citations:
        return False

    return all(
        1 <= number <= document_count
        for number in citations
    )


def is_missing_information_answer(answer):

    missing_information_phrases = [
        "does not contain information",
        "no information available",
        "information is not available",
        "not provided in the documents",
        "not available in the provided context",
        "cannot be determined from the documents",
        "context does not contain",
    ]

    normalized_answer = answer.lower()

    return any(
        phrase in normalized_answer
        for phrase in missing_information_phrases
    )


def generate_answer(prompt, model):

    account_id = settings.CLOUDFLARE_ACCOUNT_ID
    api_token = settings.CLOUDFLARE_API_TOKEN

    if not account_id or not api_token:
        raise RuntimeError(
            "Cloudflare Workers AI is not configured. "
            "Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN "
            "in your environment."
        )

    api_url = CLOUDFLARE_API_URL.format(
        account_id=account_id,
        model=model
    )

    payload = {
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are TENter AI, an enterprise intelligence "
                    "assistant. Follow the user's instructions carefully. "
                    "Use only the supplied context when answering "
                    "document-grounded questions."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.1,
        "max_tokens": 2048
    }

    http_request = urllib.request.Request(
        api_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:

        with urllib.request.urlopen(
            http_request,
            timeout=180
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:

        error_body = error.read().decode(
            "utf-8",
            errors="replace"
        )

        raise RuntimeError(
            f"Cloudflare Workers AI request failed "
            f"(HTTP {error.code}): {error_body[:1000]}"
        ) from error

    except urllib.error.URLError as error:

        raise RuntimeError(
            "Could not connect to Cloudflare Workers AI: "
            f"{error.reason}"
        ) from error

    except (TimeoutError, OSError) as error:

        raise RuntimeError(
            "Cloudflare Workers AI connection failed: "
            f"{error}"
        ) from error

    if not result.get("success", False):

        errors = result.get("errors", [])

        raise RuntimeError(
            "Cloudflare Workers AI returned an error: "
            + json.dumps(errors, ensure_ascii=False)
        )

    response_text = result.get(
        "result", {}
    ).get("response")

    if not isinstance(response_text, str) or not response_text.strip():

        raise RuntimeError(
            "Cloudflare Workers AI returned an empty or invalid answer."
        )

    return response_text.strip()


def answer_question(
    question,
    search_engine,
    model,
    top_k,
    min_similarity
):

    results = search_engine.search(
        query=question,
        top_k=top_k
    )

    if not results:

        return (
            None,
            [],
            "No document chunks were retrieved."
        )

    best_similarity = results[0]["similarity"]

    if best_similarity < min_similarity:

        return (
            None,
            results,
            "The retrieved documents are not sufficiently relevant "
            "to answer this question."
        )

    prompt = build_prompt(
        question=question,
        results=results
    )

    answer = generate_answer(
        prompt=prompt,
        model=model
    )

    if is_missing_information_answer(answer):

        print(
            "\n[INFO] Missing information detected. "
            "Citation repair skipped."
        )

        return answer, results, None

    if not has_valid_citations(answer, len(results)):

        print(
            "\n[INFO] Missing or invalid citations detected. "
            "Attempting citation repair..."
        )

        repair_prompt = build_citation_repair_prompt(
            question=question,
            results=results,
            answer=answer
        )

        repaired_answer = generate_answer(
            prompt=repair_prompt,
            model=model
        )

        if (
            has_valid_citations(
                repaired_answer,
                len(results)
            )
            and not is_missing_information_answer(repaired_answer)
        ):

            answer = repaired_answer

            print("[INFO] Citation repair successful.")

        else:

            print(
                "[WARNING] Citation repair could not produce "
                "valid citation references."
            )

    return answer, results, None


def main():

    parser = argparse.ArgumentParser(
        description="TENter AI Retrieval-Augmented Generation"
    )

    parser.add_argument(
        "--query",
        required=True,
        help="Question to ask TENter AI"
    )

    parser.add_argument(
        "--source",
        choices=["document", "incident"],
        default="document",
        help="Knowledge source to search."
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=3
    )

    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL
    )

    parser.add_argument(
        "--min-similarity",
        type=float,
        default=DEFAULT_MIN_SIMILARITY
    )

    args = parser.parse_args()

    if args.top_k < 1:
        parser.error("--top-k must be at least 1")

    if not -1.0 <= args.min_similarity <= 1.0:
        parser.error("--min-similarity must be between -1 and 1")

    source_config = SOURCES[args.source]

    if not source_config["index"].exists():
        parser.error(
            f"Embedding index not found: {source_config['index']}"
        )

    if not source_config["chunks"].exists():
        parser.error(
            f"Chunk file not found: {source_config['chunks']}"
        )

    print("\n========== TENTER AI RAG ==========")
    print(f"Knowledge source: {args.source}")

    print("\nLoading semantic search engine...")

    search_engine = SemanticSearch(
        source_config["index"],
        source_config["chunks"]
    )

    print("\nRetrieving relevant documents...")

    answer, results, refusal_reason = answer_question(
        question=args.query,
        search_engine=search_engine,
        model=args.model,
        top_k=args.top_k,
        min_similarity=args.min_similarity
    )

    print("\n========== RETRIEVED SOURCES ==========")

    for index, result in enumerate(results, start=1):

        metadata = result["metadata"]

        print(
            f"[{index}] "
            f"{metadata.get('source_file', 'Unknown')} "
            f"(Similarity: {result['similarity']:.4f})"
        )

    if refusal_reason:

        print("\n========== ANSWER ==========")

        print(
            "I couldn't find sufficiently relevant information "
            "in the available documents to answer this question."
        )

        print(f"\nReason: {refusal_reason}")

        return

    print("\n========== GENERATED ANSWER ==========")

    print(answer)


if __name__ == "__main__":
    main()
