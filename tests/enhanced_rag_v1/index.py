from pathlib import Path
import chromadb
from llama_index.core import VectorStoreIndex, Settings, StorageContext
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.ingestion import IngestionPipeline
from llama_index.readers.file import PyMuPDFReader
from llama_index.vector_stores.chroma import ChromaVectorStore

from llm import get_embed_model

# Directory paths
SCRIPT_DIR = Path(__file__).parent
DATA_DIR = SCRIPT_DIR / "data"
CHROMA_DIR = SCRIPT_DIR / "chroma_db"


def get_or_create_index(force_rebuild: bool = False) -> VectorStoreIndex:
    """
    Returns a VectorStoreIndex, either by loading from ChromaDB or building fresh.

    Args:
        force_rebuild: If True, rebuilds the index even if it exists.

    Returns:
        VectorStoreIndex ready for querying.
    """
    # Configure embedding model globally
    Settings.embed_model = get_embed_model()

    # Initialize ChromaDB persistent client
    chroma_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection_name = "enhanced_rag_collection"

    # Check if collection already exists (persistence check)
    existing_collections = [c.name for c in chroma_client.list_collections()]
    collection_exists = collection_name in existing_collections

    if collection_exists and not force_rebuild:
        print("[INFO] Loading existing index from ChromaDB...")
        chroma_collection = chroma_client.get_collection(collection_name)
        vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
        index = VectorStoreIndex.from_vector_store(vector_store)
        print(
            f"[INFO] Loaded {chroma_collection.count()} chunks from persistent storage."
        )
        return index

    # Build new index
    print("[INFO] Building new index from documents...")

    # Delete old collection if rebuilding
    if collection_exists:
        chroma_client.delete_collection(collection_name)

    # Create fresh collection
    chroma_collection = chroma_client.create_collection(collection_name)
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    # Load documents using PyMuPDFReader (extracts page-level metadata)
    documents = load_documents_with_metadata()

    if not documents:
        raise FileNotFoundError(f"No PDF files found in {DATA_DIR}")

    # Create ingestion pipeline with SentenceSplitter
    pipeline = IngestionPipeline(
        transformations=[
            SentenceSplitter(
                chunk_size=512, chunk_overlap=50, paragraph_separator="\n\n"
            ),
            get_embed_model(),
        ]
    )

    # Run the pipeline to get nodes with proper chunking
    nodes = pipeline.run(documents=documents)
    print(f"[INFO] Created {len(nodes)} chunks using SentenceSplitter.")

    # Build index with ChromaDB storage
    index = VectorStoreIndex(nodes=nodes, storage_context=storage_context)

    print(f"[INFO] Index saved to ChromaDB at: {CHROMA_DIR}")
    return index


def load_documents_with_metadata():
    """
    Loads PDF documents using PyMuPDFReader for rich metadata extraction.

    Returns:
        List of Document objects with page-level metadata (page number, filename).
    """
    reader = PyMuPDFReader()
    all_documents = []

    pdf_files = list(DATA_DIR.glob("*.pdf"))
    print(f"[INFO] Found {len(pdf_files)} PDF file(s) in {DATA_DIR}")

    for pdf_path in pdf_files:
        print(f"  - Processing: {pdf_path.name}")
        # PyMuPDFReader returns one document per page with metadata
        docs = reader.load(file_path=str(pdf_path))

        # Enrich metadata with source filename
        for doc in docs:
            doc.metadata["source_file"] = pdf_path.name
            # PyMuPDFReader already adds 'page_label' or 'page' metadata

        all_documents.extend(docs)

    print(f"[INFO] Loaded {len(all_documents)} pages total.")
    return all_documents
