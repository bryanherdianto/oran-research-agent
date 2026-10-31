import logging
import sys
from query import ask
from index import get_or_create_index

logging.basicConfig(stream=sys.stdout, level=logging.WARNING)
logging.getLogger().addHandler(logging.StreamHandler(stream=sys.stdout))


def main():
    """Run example queries demonstrating the enhanced RAG capabilities."""

    # Example 1: Basic query with citations
    print("\n[Example 1] Basic Query with Citations")
    ask("What problem does RAG solve?")

    # Example 2: Query filtered by source file
    print("\n[Example 2] Filtered Query - Specific Document")
    ask(
        "Summarize the key points",
        page_number=5,
        source_file="rag_paper.pdf",
        show_sources=True,
    )


def rebuild_index():
    """Force rebuild the index (use when documents change)."""
    print("\n[INFO] Force rebuilding index...")
    get_or_create_index(force_rebuild=True)
    print("[INFO] Index rebuilt successfully!")


if __name__ == "__main__":
    # To rebuild index: uncomment the line below
    # rebuild_index()

    main()
