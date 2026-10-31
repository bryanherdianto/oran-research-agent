from dotenv import load_dotenv
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.core import Settings
import os

# Load environment variables
load_dotenv()

# Define your GCE VM address
GCE_OLLAMA_URL = os.getenv("OLLAMA_BASE_URL")


def setup_settings():
    """Configure global LlamaIndex settings to use remote Mistral Small 3.2 via GCE."""

    Settings.llm = Ollama(
        model="mistral-small3.2",
        base_url=GCE_OLLAMA_URL,  # Added the GCE URL
        request_timeout=600.0,
        temperature=0.1,
        context_window=32000,  # Mistral Small 3.2 supports up to 128k, but using 32k for efficiency
    )

    Settings.embed_model = OllamaEmbedding(
        model_name="nomic-embed-text:latest",
        base_url="http://localhost:11434",
        request_timeout=90.0,
    )


def get_llm():
    return Settings.llm
