from typing import Optional
from llama_index.core import get_response_synthesizer, PromptTemplate
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.retrievers.bm25 import BM25Retriever
from llama_index.core.vector_stores import (
    MetadataFilter,
    MetadataFilters,
    FilterOperator,
)
from llama_index.postprocessor.flashrank_rerank import FlashRankRerank
from llama_index.core import Settings

from index import get_or_create_index
from llm import get_llm, get_embed_model

# Global Settings for local execution
Settings.llm = get_llm()
Settings.embed_model = get_embed_model()

# We use FlashRankRerank as a global reranker instance
print("[INFO] Initializing Reranker (this happens only once)...")
RERANKER = FlashRankRerank(model="ms-marco-TinyBERT-L-2-v2")

CITATION_PROMPT = PromptTemplate(
    """You are an expert Telecom research assistant. Answer the question using ONLY the provided sources.
    
    IMPORTANT RULES:
    1. cite using [Source 1], [Source 2].
    2. If the answer is in a markdown table, format it nicely.
    3. If the answer is based on an [IMAGE DIAGRAM], mention that.

    Sources:
    {context_str}

    Question: {query_str}

    Answer:"""
)


def ask(
    question: str,
    source_file: Optional[str] = None,
    doc_type: Optional[str] = None,
    source_org: Optional[str] = None,  # Added org filter
    publish_year: Optional[str] = None,  # Added year filter
    top_k: int = 10,
    rerank_top_n: int = 3,
    show_sources: bool = True,
) -> str:
    index = get_or_create_index()
    filters = build_metadata_filters(source_file, doc_type, source_org, publish_year)

    # Vector Retriever (Semantic)
    vector_retriever = index.as_retriever(similarity_top_k=top_k, filters=filters)

    # BM25 Retriever (Keyword Match)
    bm25_retriever = None
    try:
        # Pass the nodes directly if the docstore isn't cooperating
        nodes = index.docstore.docs.values()
        if nodes:
            bm25_retriever = BM25Retriever.from_defaults(
                nodes=list(nodes),  # Build from all nodes
                similarity_top_k=top_k,
            )
    except Exception as exc:
        print(f"[WARN] BM25 retriever could not build index: {exc}")

    retrievers = [vector_retriever]
    if bm25_retriever:
        retrievers.append(bm25_retriever)

    # Hybrid Fusion
    retriever = QueryFusionRetriever(
        retrievers=retrievers,
        similarity_top_k=top_k,
        mode="reciprocal_rerank",
        use_async=False,
    )

    # Update dynamic top_n for the global reranker
    RERANKER.top_n = rerank_top_n

    response_synthesizer = get_response_synthesizer(
        llm=get_llm(), text_qa_template=CITATION_PROMPT, response_mode="compact"
    )

    query_engine = RetrieverQueryEngine(
        retriever=retriever,
        node_postprocessors=[RERANKER],  # Rerank the Fused results
        response_synthesizer=response_synthesizer,
    )

    print(f"\n{'=' * 60}")
    print(f"QUESTION: {question}")
    if doc_type:
        print(f"FILTER: doc_type='{doc_type}'")
    print(f"{'=' * 60}")

    response = query_engine.query(question)

    if show_sources:
        print_citations(response.source_nodes)

    print(f"\n{'=' * 60}\nANSWER:\n{'=' * 60}")
    print(response.response)
    return response.response


def build_metadata_filters(source_file, doc_type, source_org=None, publish_year=None):
    filters = []
    if source_file:
        filters.append(
            MetadataFilter(
                key="source_file", value=source_file, operator=FilterOperator.EQ
            )
        )
    if doc_type:
        filters.append(
            MetadataFilter(key="doc_type", value=doc_type, operator=FilterOperator.EQ)
        )
    if source_org:
        filters.append(
            MetadataFilter(
                key="source_org", value=source_org, operator=FilterOperator.EQ
            )
        )
    if publish_year:
        filters.append(
            MetadataFilter(
                key="publish_year", value=publish_year, operator=FilterOperator.EQ
            )
        )

    return MetadataFilters(filters=filters) if filters else None


def print_citations(source_nodes):
    print("\n--- SOURCES ---")
    for i, node in enumerate(source_nodes, 1):
        md = node.node.metadata
        print(
            f"[{i}] File: {md.get('source_file')} | Org: {md.get('source_org')} | ID: {md.get('doc_id')}"
        )
        print(f"    Preview: {node.node.text[:150]}...")
