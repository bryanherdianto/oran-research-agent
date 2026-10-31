from dotenv import load_dotenv
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.core import Settings

# Load environment variables
load_dotenv()


def setup_settings():
    """Configure global LlamaIndex settings to use local Llama 3.1 8B via Ollama."""
    # Use Ollama for LLM
    Settings.llm = Ollama(
        model="llama3.1:8b",
        request_timeout=600.0,
        temperature=0.1,
        context_window=8192,
    )

    # Use Ollama for Embeddings
    Settings.embed_model = OllamaEmbedding(
        model_name="nomic-embed-text:latest",
        base_url="http://localhost:11434",
        request_timeout=90.0,
    )


def get_llm():
    return Settings.llm
