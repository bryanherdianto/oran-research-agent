import logging
import sys
from query import ask
from index import get_or_create_index

logging.basicConfig(stream=sys.stdout, level=logging.WARNING)


def rebuild_index():
    print("\n[INFO] Force rebuilding index...")
    get_or_create_index(force_rebuild=True)


def main():
    # To rebuild index: uncomment the line below
    rebuild_index()

    # Example 1: Query for O-RAN technical specification
    ask("What are the requirements for the O-RAN E2 interface?", source_org="O-RAN")

    # Example 2: Query for ArXiv academic paper
    ask(
        "Explain what is RAG and its advantages over traditional retrieval",
        source_org="ArXiv",
    )


if __name__ == "__main__":
    main()
