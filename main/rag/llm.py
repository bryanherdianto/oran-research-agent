import functools
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types
from llama_index.embeddings.google_genai import GoogleGenAIEmbedding
from llama_index.llms.google_genai import GoogleGenAI

# Load environment variables
load_dotenv()

LLM_MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.8-flash"
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL") or "gemini-embedding-001"


def _get_api_key() -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set. Copy .env.example to .env.")
    return api_key


def get_llm():
    """Returns the Gemini model used for agent reasoning and answer synthesis."""
    return GoogleGenAI(model=LLM_MODEL, api_key=_get_api_key())


def get_embed_model():
    """Returns the Gemini embedding model used to index and query documents."""
    return GoogleGenAIEmbedding(
        model_name=EMBED_MODEL,
        api_key=_get_api_key(),
        embed_batch_size=100,
    )


@functools.cache
def _get_client() -> genai.Client:
    # Retry server errors only. Retrying a quota error (429) would use up more quota.
    retry = types.HttpRetryOptions(attempts=3, http_status_codes=[500, 502, 503, 504])
    return genai.Client(
        api_key=_get_api_key(), http_options=types.HttpOptions(retry_options=retry)
    )


def describe_image(image_path: str, prompt: str) -> str:
    """Sends a PNG and a prompt to Gemini and returns the text response."""
    with open(image_path, "rb") as f:
        image = types.Part.from_bytes(data=f.read(), mime_type="image/png")

    response = _get_client().models.generate_content(
        model=LLM_MODEL, contents=[image, prompt]
    )
    if not response.text:
        raise ValueError("Gemini returned no text for this image.")
    return response.text
