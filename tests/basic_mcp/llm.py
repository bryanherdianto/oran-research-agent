import os
from dotenv import load_dotenv
from llama_index.llms.google_genai import GoogleGenAI
from llama_index.embeddings.google_genai import GoogleGenAIEmbedding
from llama_index.core import Settings

# Load environment variables
load_dotenv()


def setup_settings():
    """Configure global LlamaIndex settings to use the latest Google GenAI SDK."""
    api_key = os.getenv("GEMINI_API_KEY")

    # Use GoogleGenAI instead of Gemini
    Settings.llm = GoogleGenAI(
        model="models/gemini-2.5-flash-lite", api_key=api_key, temperature=0.1
    )

    # Use GoogleGenAIEmbedding instead of GeminiEmbedding
    Settings.embed_model = GoogleGenAIEmbedding(
        model_name="models/text-embedding-004", api_key=api_key
    )


def get_llm():
    return Settings.llm
