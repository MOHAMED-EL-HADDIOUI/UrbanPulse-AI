#!/usr/bin/env python3
"""Build (or rebuild) the TF-IDF knowledge index for the copilot.

Usage:
    python scripts/build_knowledge_index.py [--force]

The index caches to ``data/vector_index`` and is content-addressed by a hash
of the corpus, so rebuilding is cheap and idempotent.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from urbanpulse.llm.knowledge import KnowledgeIndex  # noqa: E402
from urbanpulse.settings import settings  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Rebuild even if cached")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )

    settings.ensure_dirs()
    index = KnowledgeIndex(settings).build(force=args.force)
    docs = {c.doc_id for c in index.chunks}
    print(
        f"Knowledge index ready: {len(index.chunks)} chunks from {len(docs)} docs ({sorted(docs)})"
    )
    sample = index.retrieve("how does anomaly detection work", top_k=2)
    for hit in sample:
        print(f"  sample hit: {hit['doc_id']} § {hit['section']} (score {hit['score']:.3f})")
    return 0 if index.chunks else 1


if __name__ == "__main__":
    raise SystemExit(main())
