from llama_index.core.tools import FunctionTool
from .index import get_or_create_index
import os

# Global variable to cache the index in memory
_GLOBAL_INDEX = None

def query_rag_knowledge_base(question: str) -> str:
    """
    Queries the local RAG knowledge base containing Technical Specifications (3GPP, O-RAN)
    and Academic Papers (ArXiv, IEEE).

    Use this tool when you need to answer technical questions based on the downloaded documents.
    """
    global _GLOBAL_INDEX
    try:
        force_rebuild = os.environ.get("REBUILD_INDEX", "false").lower() == "true"
        
        # Initialize or update index if force_rebuild is requested or if not already loaded
        if _GLOBAL_INDEX is None or force_rebuild:
            _GLOBAL_INDEX = get_or_create_index(force_rebuild=force_rebuild)
            # Reset the environment variable after rebuild to avoid continuous rebuilds
            if force_rebuild:
                os.environ["REBUILD_INDEX"] = "false"
        
        query_engine = _GLOBAL_INDEX.as_query_engine(similarity_top_k=5)
        response = query_engine.query(question)
        return str(response)
    except Exception as e:
        return f"Error querying RAG: {str(e)}"


def get_rag_tool():
    return FunctionTool.from_defaults(
        fn=query_rag_knowledge_base,
        name="query_rag_knowledge_base",
        description="Queries the local RAG knowledge base for technical specifications and papers.",
    )
