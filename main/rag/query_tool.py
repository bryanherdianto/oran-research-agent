from llama_index.core.tools import FunctionTool

from .index import get_index, scan_files


def query_rag_knowledge_base(question: str) -> str:
    """
    Queries the local RAG knowledge base containing Technical Specifications (3GPP, O-RAN)
    and Academic Papers (ArXiv, IEEE).

    Use this tool when you need to answer technical questions based on the downloaded documents.
    """
    if not scan_files():
        return (
            "The library is empty. Use a fetch tool to download relevant documents, "
            "then query again, or ask the user to upload some."
        )

    try:
        query_engine = get_index().as_query_engine(similarity_top_k=5)
        return str(query_engine.query(question))
    except Exception as e:
        return f"Error querying RAG: {str(e)}"


def get_rag_tool():
    return FunctionTool.from_defaults(
        fn=query_rag_knowledge_base,
        name="query_rag_knowledge_base",
        description="Queries the local RAG knowledge base for technical specifications and papers.",
    )
