from llama_index.llms.ollama import Ollama
from llama_index.embeddings.ollama import OllamaEmbedding
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Define your GCE VM address
GCE_OLLAMA_URL = os.getenv("OLLAMA_BASE_URL")


def get_llm():
    """
    Returns a local Llama 3.1 8B or GCE Mistral Small 3.2 24B LLM running via Ollama.
    """
    # return Ollama(
    #     model="llama3.1:8b",
    #     request_timeout=600.0,
    #     temperature=0.1,
    #     context_window=8192,
    # )

    return Ollama(
        model="mistral-small3.2",
        base_url=GCE_OLLAMA_URL,
        request_timeout=600.0,
        temperature=0.1,
        context_window=32000,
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
