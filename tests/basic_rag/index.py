import os
from pathlib import Path
from dotenv import load_dotenv
from llama_index.core import SimpleDirectoryReader, VectorStoreIndex, Settings
from llama_index.embeddings.gemini import GeminiEmbedding

load_dotenv()

# Get the directory where this script is located
SCRIPT_DIR = Path(__file__).parent
DATA_DIR = SCRIPT_DIR / "data"


def build_index():
    # Configure Gemini embeddings
    Settings.embed_model = GeminiEmbedding(
        model_name="models/text-embedding-004", api_key=os.getenv("GEMINI_API_KEY")
    )

    reader = SimpleDirectoryReader(input_dir=str(DATA_DIR), required_exts=[".pdf"])
    documents = reader.load_data()

    index = VectorStoreIndex.from_documents(documents)
    return index
