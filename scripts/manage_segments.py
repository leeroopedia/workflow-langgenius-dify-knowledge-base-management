#!/usr/bin/env python3
"""
Manage segments in a knowledge base document.

Browse, search, enable/disable, and edit text segments
after document indexing is complete.

Usage:
    python scripts/manage_segments.py list --api-key <key> --dataset-id <id> --document-id <id>
    python scripts/manage_segments.py search --api-key <key> --dataset-id <id> --document-id <id> --keyword "term"
    python scripts/manage_segments.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dify_knowledge.client import DifyKnowledgeClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def cmd_list(client: DifyKnowledgeClient, args: argparse.Namespace) -> None:
    """List segments in a document."""
    segments = client.segments.list_segments(
        args.dataset_id,
        args.document_id,
        page=args.page,
        limit=args.limit,
    )
    for seg in segments:
        status = "enabled" if seg.enabled else "disabled"
        print(
            f"  [{seg.position:3d}] {seg.id} | {status:8s} | "
            f"{seg.word_count:5d} words | {seg.content[:70]}..."
        )
    print(f"\nShowing {len(segments)} segments (page {args.page})")


def cmd_search(client: DifyKnowledgeClient, args: argparse.Namespace) -> None:
    """Search segments by keyword."""
    segments = client.segments.list_segments(
        args.dataset_id,
        args.document_id,
        keyword=args.keyword,
        limit=args.limit,
    )
    print(f"Segments matching '{args.keyword}': {len(segments)}")
    for seg in segments:
        print(f"  [{seg.position}] {seg.id} | {seg.content[:100]}...")


def cmd_enable(client: DifyKnowledgeClient, args: argparse.Namespace) -> None:
    """Enable a segment."""
    client.segments.enable_segment(args.dataset_id, args.document_id, args.segment_id)
    print(f"Enabled segment {args.segment_id}")


def cmd_disable(client: DifyKnowledgeClient, args: argparse.Namespace) -> None:
    """Disable a segment."""
    client.segments.disable_segment(args.dataset_id, args.document_id, args.segment_id)
    print(f"Disabled segment {args.segment_id}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--base-url", default=None, help="Dify API base URL")
    parser.add_argument("--api-key", default=None, help="Dify API key")
    parser.add_argument("--config", default=None, help="Config YAML file path")
    parser.add_argument("--dataset-id", required=True, help="Dataset ID")
    parser.add_argument("--document-id", required=True, help="Document ID")

    subparsers = parser.add_subparsers(dest="action", help="Action to perform")

    p = subparsers.add_parser("list", help="List segments")
    p.add_argument("--page", type=int, default=1)
    p.add_argument("--limit", type=int, default=20)

    p = subparsers.add_parser("search", help="Search segments by keyword")
    p.add_argument("--keyword", required=True, help="Search keyword")
    p.add_argument("--limit", type=int, default=20)

    p = subparsers.add_parser("enable", help="Enable a segment")
    p.add_argument("--segment-id", required=True)

    p = subparsers.add_parser("disable", help="Disable a segment")
    p.add_argument("--segment-id", required=True)

    args = parser.parse_args()

    if not args.action:
        parser.print_help()
        sys.exit(1)

    client = DifyKnowledgeClient(
        base_url=args.base_url,
        api_key=args.api_key,
        config_path=args.config,
    )

    actions = {
        "list": cmd_list,
        "search": cmd_search,
        "enable": cmd_enable,
        "disable": cmd_disable,
    }

    handler = actions.get(args.action)
    if handler:
        handler(client, args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
