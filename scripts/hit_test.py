#!/usr/bin/env python3
"""
Run retrieval hit testing against a knowledge base.

Tests query quality by running a search and displaying matched segments
with their relevance scores. Optionally compares results across all
search methods (keyword, semantic, full-text, hybrid).

Usage:
    python scripts/hit_test.py --api-key <key> --dataset-id <id> --query "your question"
    python scripts/hit_test.py --api-key <key> --dataset-id <id> --query "your question" --compare
    python scripts/hit_test.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dify_knowledge.client import DifyKnowledgeClient
from dify_knowledge.models.dataset import SearchMethod

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--base-url", default=None, help="Dify API base URL")
    parser.add_argument("--api-key", default=None, help="Dify API key")
    parser.add_argument("--config", default=None, help="Config YAML file path")
    parser.add_argument("--dataset-id", required=True, help="Dataset ID to test")
    parser.add_argument("--query", required=True, help="Test query text")
    parser.add_argument("--top-k", type=int, default=5, help="Number of results")
    parser.add_argument(
        "--search-method",
        default="hybrid_search",
        choices=["keyword_search", "semantic_search", "full_text_search", "hybrid_search"],
        help="Search strategy",
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Compare results across all search methods",
    )
    args = parser.parse_args()

    client = DifyKnowledgeClient(
        base_url=args.base_url,
        api_key=args.api_key,
        config_path=args.config,
    )

    if args.compare:
        logger.info("Comparing all search methods for: '%s'", args.query)
        results = client.retrieval.compare_search_methods(
            dataset_id=args.dataset_id,
            query=args.query,
            top_k=args.top_k,
        )
        for method_name, response in results.items():
            print(f"\n{'=' * 60}")
            print(f"Method: {method_name} ({len(response.records)} results)")
            print("=" * 60)
            for i, record in enumerate(response.records, 1):
                content = record.segment.get("content", "")[:120]
                print(f"  [{i}] score={record.score:.4f} | {content}...")
    else:
        method = SearchMethod(args.search_method)
        result = client.retrieval.hit_test(
            dataset_id=args.dataset_id,
            query=args.query,
            search_method=method,
            top_k=args.top_k,
        )

        print(f"\nQuery: {args.query}")
        print(f"Method: {args.search_method}")
        print(f"Results: {len(result.records)}")
        print("-" * 60)

        for i, record in enumerate(result.records, 1):
            content = record.segment.get("content", "")[:200]
            doc_name = record.segment.get("document", {}).get("name", "unknown")
            print(f"\n  [{i}] Score: {record.score:.4f}")
            print(f"      Document: {doc_name}")
            print(f"      Content: {content}...")


if __name__ == "__main__":
    main()
