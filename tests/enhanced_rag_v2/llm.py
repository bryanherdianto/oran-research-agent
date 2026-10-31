from llama_index.llms.ollama import Ollama
from llama_index.embeddings.ollama import OllamaEmbedding


def get_llm():
    """
    Returns a local Llama 3.1 8B LLM running via Ollama.
    """
    return Ollama(
        model="llama3.1:8b",
        request_timeout=600.0,
        temperature=0.1,
        context_window=8192,
    )


def get_embed_model():
    """
    Returns a local nomic-embed-text embedding model via Ollama.
    """
    return OllamaEmbedding(
        model_name="nomic-embed-text:latest",
        base_url="http://localhost:11434",
        request_timeout=90.0,
        embed_batch_size=1,
    )
