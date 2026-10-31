from typing import Optional, List
from llama_index.core import get_response_synthesizer, PromptTemplate
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.vector_stores import (
    MetadataFilter,
    MetadataFilters,
    FilterOperator,
)
from llama_index.postprocessor.flashrank_rerank import FlashRankRerank

from index import get_or_create_index
from llm import get_llm


# Citation prompt template that instructs the LLM to use [Source X] format
CITATION_PROMPT = PromptTemplate(
    """You are an expert research assistant. Answer the question using ONLY the provided sources.

    IMPORTANT RULES:
    1. You are given numbered sources below (Source 1, Source 2, Source 3, etc.).
    2. ONLY cite using [Source 1], [Source 2], [Source 3], etc. based on the sources I provide below.
    3. IGNORE any citation numbers like [7], [9], [21] that appear INSIDE the source text - those are from the original document and are NOT valid citations for your answer.
    4. If the sources don't contain enough information, say "I cannot find this information in the provided sources."
    5. Be specific and quote relevant passages when possible.

    Sources:
    {context_str}

    Question: {query_str}

    Answer (cite ONLY as [Source 1], [Source 2], or [Source 3] based on the sources above):"""
)


def ask(
    question: str,
    source_file: Optional[str] = None,
    page_number: Optional[int] = None,
    top_k: int = 5,
    rerank_top_n: int = 3,
    show_sources: bool = True,
) -> str:
    """
    Query the RAG system with optional metadata filtering and citation output.

    Args:
        question: The user's question.
        source_file: Filter to specific PDF filename (e.g., "paper.pdf").
        page_number: Filter to specific page number.
        top_k: Number of initial candidates to retrieve.
        rerank_top_n: Number of results after re-ranking.
        show_sources: Whether to print source citations.

    Returns:
        The LLM's response with citations.
    """
    # Get or load the persistent index
    index = get_or_create_index()

    # Build metadata filters if specified
    filters = build_metadata_filters(source_file, page_number)

    # Create retriever with optional filters
    retriever = index.as_retriever(similarity_top_k=top_k, filters=filters)

    # Configure FlashRank re-ranker
    reranker = FlashRankRerank(top_n=rerank_top_n, model="ms-marco-MiniLM-L-12-v2")

    # Build response synthesizer with citation prompt
    response_synthesizer = get_response_synthesizer(
        llm=get_llm(), text_qa_template=CITATION_PROMPT, response_mode="compact"
    )

    # Create query engine with re-ranking
    query_engine = RetrieverQueryEngine(
        retriever=retriever,
        node_postprocessors=[reranker],
        response_synthesizer=response_synthesizer,
    )

    # Execute query
    print(f"\n{'=' * 60}")
    print(f"QUESTION: {question}")
    if source_file:
        print(f"FILTER: source_file = '{source_file}'")
    if page_number is not None:
        print(f"FILTER: source (page) = {page_number}")
    print(f"{'=' * 60}")

    response = query_engine.query(question)

    # Warn if no sources matched the filter
    if not response.source_nodes and (source_file or page_number is not None):
        print("\n[WARNING] No documents matched your filter criteria!")
        print(f"  - Check that '{source_file or ''}' exists in the index.")
        print("  - Available files can be checked by querying without filters.")

    # Print citations if requested
    if show_sources:
        print_citations(response.source_nodes)

    # Print final answer
    print(f"\n{'=' * 60}")
    print("ANSWER:")
    print(f"{'=' * 60}")
    print(response.response)

    return response.response


def build_metadata_filters(
    source_file: Optional[str] = None, page_number: Optional[int] = None
) -> Optional[MetadataFilters]:
    """
    Builds metadata filters for the retriever.

    Args:
        source_file: Filter by source filename.
        page_number: Filter by page number.

    Returns:
        MetadataFilters object or None if no filters specified.
    """
    filter_list: List[MetadataFilter] = []

    if source_file:
        filter_list.append(
            MetadataFilter(
                key="source_file", value=source_file, operator=FilterOperator.EQ
            )
        )

    if page_number is not None:
        filter_list.append(
            MetadataFilter(
                key="source", value=str(page_number), operator=FilterOperator.EQ
            )
        )

    if filter_list:
        return MetadataFilters(filters=filter_list)

    return None


def print_citations(source_nodes):
    """
    Prints formatted citation information from source nodes.

    Args:
        source_nodes: List of NodeWithScore objects from the retriever.
    """
    print(f"\n{'=' * 60}")
    print("SOURCES USED:")
    print(f"{'=' * 60}")

    if not source_nodes:
        print("No sources retrieved.")
        return

    for i, node in enumerate(source_nodes, 1):
        metadata = node.node.metadata
        score = node.score if hasattr(node, "score") else "N/A"

        # Extract metadata fields
        source_file = metadata.get("source_file", metadata.get("file_name", "Unknown"))
        page = metadata.get("page_label", metadata.get("page", "N/A"))

        print(f"\n[Source {i}]")
        print(f"  File: {source_file}")
        print(f"  Page: {page}")
        print(
            f"  Relevance Score: {score:.4f}"
            if isinstance(score, float)
            else f"  Relevance Score: {score}"
        )
        print(f"  Content Preview: {node.node.text[:200]}...")
        print("-" * 40)
