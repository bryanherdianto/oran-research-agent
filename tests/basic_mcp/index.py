from llama_index.core import VectorStoreIndex
from mcp_arxiv import fetch_arxiv_papers


def build_index(topic: str):
    docs = fetch_arxiv_papers(topic)
    index = VectorStoreIndex.from_documents(docs)
    return index
