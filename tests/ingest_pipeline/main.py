import os
import sys
import zipfile
import shutil
from pathlib import Path

# Add parent directory to path so we can import internal modules if needed
sys.path.append(str(Path(__file__).parent.parent))

from llama_index.core import (
    SimpleDirectoryReader,
    VectorStoreIndex,
    StorageContext,
    Settings,
)
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.ollama import OllamaEmbedding
import chromadb

# Import our custom crawlers
import crawlers

# Configuration
DATA_ROOT = "data_ingest"
CHROMA_DB_PATH = "../chroma_db"  # Persist one level up
COLLECTION_NAME = "telecom_rag"


def setup_directories():
    """Ensure data directories exist."""
    dirs = [
        f"{DATA_ROOT}/arxiv",
        f"{DATA_ROOT}/3gpp",
        f"{DATA_ROOT}/oran",
        f"{DATA_ROOT}/oai",
        f"{DATA_ROOT}/academic",
        f"{DATA_ROOT}/processed",  # Where we put unzipped/clean PDFs
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)
    return dirs


def extract_zips(source_dir, dest_dir):
    """Extracts any downloaded ZIP files (common for 3GPP)."""
    for file in os.listdir(source_dir):
        if file.endswith(".zip"):
            file_path = os.path.join(source_dir, file)
            print(f"[INFO] Unzipping {file}...")
            try:
                with zipfile.ZipFile(file_path, "r") as zip_ref:
                    zip_ref.extractall(dest_dir)
            except zipfile.BadZipFile:
                print(f"[ERROR] Bad zip file: {file}")


def run_ingestion():
    # Setup
    arxiv_dir, three_gpp_dir, oran_dir, oai_dir, academic_dir, processed_dir = (
        setup_directories()
    )

    # Fetch ArXiv
    crawlers.fetch_arxiv_papers(
        query="O-RAN Alliance", max_results=2, save_dir=arxiv_dir
    )

    # Fetch 3GPP Specs
    crawlers.fetch_3gpp_spec(
        series="38", spec_number="331", release="Rel-18", save_dir=three_gpp_dir
    )  # RRC

    # Fetch O-RAN Specs (Selenium)
    crawlers.fetch_oran_specs(save_dir=oran_dir)

    # Fetch OAI Docs (GitLab)
    crawlers.fetch_oai_docs(save_dir=oai_dir)

    # Fetch IEEE/ACM Papers (OpenAlex)
    crawlers.fetch_openalex_papers(
        query="5G NR-U Coexistence",
        organization="IEEE",
        max_results=2,
        save_dir=academic_dir,
    )
    crawlers.fetch_openalex_papers(
        query="Edge Computing ORAN",
        organization="ACM",
        max_results=2,
        save_dir=academic_dir,
    )

    # 3GPP usually comes in Zips containing Docs/PDFs. Extract them.
    extract_zips(three_gpp_dir, processed_dir)

    # Copy direct PDFs/MDs from other folders to processed folder
    for folder in [arxiv_dir, oran_dir, oai_dir, academic_dir]:
        for file in os.listdir(folder):
            if file.endswith((".pdf", ".md", ".docx")):
                shutil.copy(
                    os.path.join(folder, file), os.path.join(processed_dir, file)
                )

    print(f"[INFO] All documents consolidated in: {processed_dir}")

    # Initialize ChromaDB Client
    chroma_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
    chroma_collection = chroma_client.get_or_create_collection(COLLECTION_NAME)
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)

    # Configure Ollama Embedding
    print("[INFO] Connecting to Ollama (nomic-embed-text)...")
    Settings.embed_model = OllamaEmbedding(
        model_name="nomic-embed-text:latest",
        base_url="http://localhost:11434",
        ollama_additional_kwargs={"mirostat": 0},
    )

    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    # Create Document Loader
    reader = SimpleDirectoryReader(
        input_dir=processed_dir, recursive=True, required_exts=[".pdf", ".docx"]
    )

    print("[INFO] Loading documents (this may take a while)...")
    documents = reader.load_data()
    print(f"[INFO] Loaded {len(documents)} document pages.")

    # Configure Text Splitter (Chunking)
    Settings.text_splitter = SentenceSplitter(chunk_size=512, chunk_overlap=100)

    # Ingest into Vector Store
    print("[INFO] creating embeddings and indexing...")
    VectorStoreIndex.from_documents(
        documents, storage_context=storage_context, show_progress=True
    )

    print(
        f"[SUCCESS] Ingestion complete! Data stored in '{CHROMA_DB_PATH}' collection '{COLLECTION_NAME}'"
    )


if __name__ == "__main__":
    run_ingestion()
