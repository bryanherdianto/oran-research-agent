from llama_index.core import VectorStoreIndex, SimpleDirectoryReader
from mcp_crawlers import fetch_arxiv_papers


def build_index(topic: str):
    # fetch_arxiv_papers now returns a list of file paths
    file_paths = fetch_arxiv_papers(topic)
    
    if not file_paths:
        return None
        
    # Load the actual content of the downloaded PDFs
    reader = SimpleDirectoryReader(input_files=file_paths)
    docs = reader.load_data()
    
    index = VectorStoreIndex.from_documents(docs)
    return index
