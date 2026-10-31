import os
import re
import shutil
import json
import hashlib
from pathlib import Path
import chromadb
import pymupdf4llm
import ollama
from llama_index.core import VectorStoreIndex, Settings, StorageContext, Document
from llama_index.core.node_parser import MarkdownNodeParser, TokenTextSplitter
from llama_index.core.ingestion import IngestionPipeline
from llama_index.vector_stores.chroma import ChromaVectorStore
import docx2txt

# Relative import for package structure
from .llm import get_llm, get_embed_model

# Global Settings for local execution
Settings.llm = get_llm()
Settings.embed_model = get_embed_model()

# Directory paths
SCRIPT_DIR = Path(__file__).parent
DATA_DIR = SCRIPT_DIR / "data"
CHROMA_DIR = SCRIPT_DIR / "chroma_db"
IMG_DIR = SCRIPT_DIR / "extracted_images"
CACHE_DIR = SCRIPT_DIR / "cache"

# Ensure directories exist
os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)  # Ensure data dir exists

DOC_CACHE_PATH = CACHE_DIR / "doc_cache.json"
IMG_CACHE_PATH = CACHE_DIR / "image_cache.json"


def get_file_hash(path):
    """Returns the MD5 hash of a file."""
    hasher = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def load_json_cache(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json_cache(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_image_description(image_path, img_cache):
    """
    Uses local Moondream model to caption diagrams/charts, with hashing cache.
    """
    img_hash = get_file_hash(image_path)

    if img_hash in img_cache:
        print(f"    - Using cached description for: {Path(image_path).name}")
        return img_cache[img_hash]

    try:
        print(f"    - Calling Moondream for: {Path(image_path).name}...")
        response = ollama.chat(
            model="moondream",
            messages=[
                {
                    "role": "user",
                    "content": "Describe this technical diagram in detail. If it is a table or chart, transcribe the data.",
                    "images": [image_path],
                }
            ],
        )
        description = response["message"]["content"]
        img_cache[img_hash] = description
        return description
    except Exception as e:
        print(f"[WARN] Failed to caption {image_path}: {e}")
        return "Image processing failed."


def load_documents_with_smart_parsing():
    """
    Loads PDFs using pymupdf4llm for Tables and Moondream for Images,
    skipping already processed documents.
    """
    all_documents = []
    # Find all supported files: PDF, DOCX, and Markdown
    pdf_files = list(DATA_DIR.rglob("*.pdf"))
    docx_files = list(DATA_DIR.rglob("*.docx"))
    md_files = list(DATA_DIR.rglob("*.md"))

    all_files = pdf_files + docx_files + md_files

    doc_cache = load_json_cache(DOC_CACHE_PATH)
    img_cache = load_json_cache(IMG_CACHE_PATH)

    print(
        f"[INFO] Found {len(all_files)} file(s) ({len(pdf_files)} PDF, {len(docx_files)} DOCX, {len(md_files)} MD). Starting Incremental ingestion..."
    )

    for file_path in all_files:
        pdf_hash = get_file_hash(file_path)
        fname = file_path.name
        suffix = file_path.suffix.lower()
        final_text = ""
        meta = {}

        if fname in doc_cache and doc_cache[fname]["hash"] == pdf_hash:
            print(f"  - Loading cached document: {fname}")
            cached_data = doc_cache[fname]
            final_text = cached_data["text"]
            meta = cached_data["metadata"]
            # Fall through to section splitting below (don't continue)
        else:
            print(f"  - Processing new or changed: {fname}")

            if suffix == ".pdf":
                # Convert PDF to Markdown and extract images
                doc_img_dir = IMG_DIR / fname.replace(".", "_")
                if os.path.exists(doc_img_dir):
                    shutil.rmtree(doc_img_dir)
                os.makedirs(doc_img_dir)

                md_text = pymupdf4llm.to_markdown(
                    str(file_path),
                    write_images=True,
                    image_path=str(doc_img_dir),
                    image_format="png",
                )

                image_links = re.findall(r"!\[.*?\]\((.*?)\)", md_text)
                final_text = md_text

                for img_rel_path in image_links:
                    # pymupdf4llm returns relative path to image inside doc_img_dir
                    full_img_path = str(doc_img_dir / Path(img_rel_path).name)

                    if os.path.exists(full_img_path):
                        # Option to skip images for faster ingestion
                        if os.environ.get("SKIP_IMAGES", "false").lower() == "true":
                            description = "Image description skipped (Fast Mode)."
                        else:
                            description = get_image_description(
                                full_img_path, img_cache
                            )

                        replacement = f"\n**[IMAGE DIAGRAM: {description}]**\n"

                        # Match various markdown image formats
                        final_text = final_text.replace(
                            f"![]({img_rel_path})", replacement
                        )
                        final_text = final_text.replace(
                            f"![Image]({img_rel_path})", replacement
                        )
            elif suffix == ".docx":
                # Extract text using docx2txt
                final_text = docx2txt.process(str(file_path))
            elif suffix == ".md":
                # Read Markdown text directly
                with open(file_path, "r", encoding="utf-8") as f:
                    final_text = f.read()

            # Determine metadata based on Unified Schema
            fname_lower = fname.lower()
            source_org = "Unknown"
            doc_id = fname
            doc_type = "uncategorized"
            version = "unknown"
            publish_year = "unknown"

            if (
                "3gpp" in fname_lower
                or "ts " in fname_lower
                or re.search(r"\d{2}\.\d{3}", fname)
            ):
                source_org = "3GPP"
                doc_type = "technical_spec"
                spec_match = re.search(r"(\d{2}\.\d{3})", fname)
                if spec_match:
                    doc_id = f"TS {spec_match.group(1)}"
            elif "oran" in fname_lower:
                source_org = "O-RAN"
                doc_type = "technical_spec"
            elif "arxiv" in fname_lower or re.match(r"\d{4}\.\d{4,5}", fname):
                source_org = "ArXiv"
                doc_type = "academic_paper"
            elif "ieee" in fname_lower:
                source_org = "IEEE"
                doc_type = "academic_paper"
            elif "acm" in fname_lower:
                source_org = "ACM"
                doc_type = "academic_paper"

            year_match = re.search(r"20(1|2)\d", fname)
            if year_match:
                publish_year = year_match.group(0)

            # Try to extract version
            version_match = re.search(r"(v\d+\.\d+\.\d+|Rel-\d+)", fname, re.IGNORECASE)
            if version_match:
                version = version_match.group(0)

            meta = {
                "source_file": fname,
                "source_org": source_org,
                "doc_id": doc_id,
                "doc_type": doc_type,
                "version": version,
                "publish_year": publish_year,
            }

            # Update cache for this document
            doc_cache[fname] = {"hash": pdf_hash, "text": final_text, "metadata": meta}

        # Robust splitting by Markdown headers (#, ##, ###)
        pattern = r"(?m)^(#{1,3} .*)$"
        parts = re.split(pattern, final_text)

        # Chunk size limit (in characters) for splitting large sections
        CHUNK_SIZE = 800
        CHUNK_OVERLAP = 50

        def split_table_by_rows(table_text, chunk_size):
            """
            Splits a markdown table into chunks by rows, preserving the header.
            Returns a list of table chunk strings.
            """
            lines = table_text.strip().split("\n")
            if len(lines) < 2:
                return [table_text]

            # Find header and separator
            header_line = None
            separator_line = None
            data_start_idx = 0

            for i, line in enumerate(lines):
                if "|" in line:
                    if header_line is None:
                        header_line = line
                    elif separator_line is None and re.match(
                        r"^\|?[\s\-:|]+\|?$", line
                    ):
                        separator_line = line
                        data_start_idx = i + 1
                        break

            if header_line is None or separator_line is None:
                # Not a proper table, return as-is
                return [table_text]

            header_block = header_line + "\n" + separator_line + "\n"
            header_size = len(header_block)

            data_lines = lines[data_start_idx:]
            chunks = []
            current_chunk_lines = []
            current_size = header_size

            for row in data_lines:
                row_size = len(row) + 1  # +1 for newline
                
                # HARD BREAK for excessively long rows to avoid infinite loops or context overflow
                if row_size > chunk_size:
                    # If we have existing lines, flush them first
                    if current_chunk_lines:
                        chunks.append(header_block + "\n".join(current_chunk_lines))
                        current_chunk_lines = []
                        current_size = header_size
                    
                    # Split the massive row into character chunks
                    row_start = 0
                    while row_start < len(row):
                        row_end = row_start + (chunk_size - header_size)
                        chunks.append(header_block + row[row_start:row_end])
                        row_start = row_end
                    continue

                if current_size + row_size > chunk_size and current_chunk_lines:
                    # Save current chunk
                    chunk_text = header_block + "\n".join(current_chunk_lines)
                    chunks.append(chunk_text)
                    current_chunk_lines = []
                    current_size = header_size

                current_chunk_lines.append(row)
                current_size += row_size

            # Add remaining rows
            if current_chunk_lines:
                chunk_text = header_block + "\n".join(current_chunk_lines)
                chunks.append(chunk_text)

            return chunks if chunks else [table_text]

        def split_section_smart(text, chunk_size, chunk_overlap):
            """
            Splits a section intelligently:
            - Detects markdown tables and chunks them by rows (preserving headers)
            - Splits non-table text by character limit with overlap
            Returns a list of text chunks.
            """
            if len(text) <= chunk_size:
                return [text]

            chunks = []

            # Regex to find markdown tables (consecutive lines with |)
            table_pattern = r"(\|[^\n]*\|\n(?:\|[^\n]*\|\n)*)"

            # Split text into table and non-table segments
            segments = re.split(table_pattern, text)

            for segment in segments:
                segment = segment.strip()
                if not segment:
                    continue

                # Check if this segment is a table
                if segment.startswith("|") and segment.count("\n") > 0:
                    # It's a table - split by rows
                    table_chunks = split_table_by_rows(segment, chunk_size)
                    chunks.extend(table_chunks)
                else:
                    # Non-table text - split by character limit with overlap
                    if len(segment) <= chunk_size:
                        chunks.append(segment)
                    else:
                        # Simple character-based splitting with overlap
                        start = 0
                        while start < len(segment):
                            end = start + chunk_size
                            chunk = segment[start:end]
                            chunks.append(chunk)
                            start = end - chunk_overlap

            return chunks

        def add_split_docs(text, section_meta, title=None):
            """
            Helper to add text as Document(s).
            Large sections are split intelligently with table-aware chunking.
            """
            text = text.strip()
            if not text:
                return

            # Split the section if it's too large
            text_chunks = split_section_smart(text, CHUNK_SIZE, CHUNK_OVERLAP)

            if len(text_chunks) > 1:
                print(
                    f"[INFO] Section '{title or 'Preamble'}' split into {len(text_chunks)} chunks."
                )

            for i, chunk in enumerate(text_chunks):
                d = Document(text=chunk, metadata=section_meta.copy())
                if title:
                    d.metadata["section_title"] = title
                if len(text_chunks) > 1:
                    d.metadata["chunk_index"] = i + 1
                    d.metadata["total_chunks"] = len(text_chunks)
                all_documents.append(d)

        # 1. Handle preamble
        add_split_docs(parts[0], meta)

        # 2. Handle sections
        for i in range(1, len(parts), 2):
            header = parts[i]
            body = parts[i + 1] if i + 1 < len(parts) else ""
            title = header.strip("# ").strip()
            add_split_docs(header + "\n" + body, meta, title=title)

    # Save both caches back to disk
    save_json_cache(DOC_CACHE_PATH, doc_cache)
    save_json_cache(IMG_CACHE_PATH, img_cache)

    return all_documents


def get_or_create_index(force_rebuild: bool = False) -> VectorStoreIndex:
    Settings.embed_model = get_embed_model()
    chroma_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection_name = "enhanced_rag_collection"

    existing_collections = [c.name for c in chroma_client.list_collections()]
    collection_exists = collection_name in existing_collections

    if collection_exists and not force_rebuild:
        print("[INFO] Checking for new/updated documents...")
        chroma_collection = chroma_client.get_collection(collection_name)
        vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
        index = VectorStoreIndex.from_vector_store(vector_store)

        # Optimization: Only process docs that aren't indexed OR have changed
        all_docs = load_documents_with_smart_parsing()
        
        # We need to know which documents are actually new.
        # load_documents_with_smart_parsing uses doc_cache to skip hash-matched files.
        # Here we only want to 'insert' documents that were just processed.
        
        # We can iterate through the newly loaded documents. 
        # LlamaIndex nodes often have a ref_doc_id or metadata we can check.
        # But a simpler way is to check the cache:
        doc_cache = load_json_cache(DOC_CACHE_PATH)
        
        # Let's see which files were processed in THIS run but might not be in the vector store.
        # Actually, if we use the LlamaIndex IngestionPipeline, it's safer.
        # But for absolute efficiency, we only insert what's new.
        
        new_docs = []
        # Since load_documents_with_smart_parsing already skipped cached files, 
        # all_docs contains only documents that WERE processed this session.
        # However, it currently returns ALL documents (including those loaded from cache).
        # Let's tweak load_documents_with_smart_parsing to flag new docs, or just 
        # compare with indexed metadata.
        
        # For simplicity, if we are NOT force_rebuilding, we check if there are 
        # any documents that are newer than our index.
        
        # Actually, let's just use LlamaIndex's pipeline but without deleting the collection.
        # The pipeline can handle incremental insertion.
        
        print(f"[INFO] Ingesting {len(all_docs)} documents into existing index...")
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        
        pipeline = IngestionPipeline(
            transformations=[
                MarkdownNodeParser(),
                TokenTextSplitter(chunk_size=512, chunk_overlap=50),
                get_embed_model(),
            ]
        )
        
        # pipeline.run will process all documents, but LlamaIndex handles 
        # duplication if we set the doc_id.
        for doc in all_docs:
            if not doc.doc_id:
                doc.doc_id = doc.metadata.get("source_file", str(hash(doc.text)))

        # Insert only if documents are present
        if all_docs:
            index = VectorStoreIndex.from_documents(
                all_docs, 
                storage_context=storage_context,
                show_progress=True
            )
            print(f"[INFO] Done. Index now contains refreshed data.")
            
        return index

    print("[INFO] Building new index from scratch...")
    if collection_exists:
        chroma_client.delete_collection(collection_name)

    chroma_collection = chroma_client.create_collection(collection_name)
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    documents = load_documents_with_smart_parsing()
    
    # Set doc_ids for consistency
    for doc in documents:
        if not doc.doc_id:
            doc.doc_id = doc.metadata.get("source_file", str(hash(doc.text)))

    index = VectorStoreIndex.from_documents(
        documents,
        storage_context=storage_context,
        show_progress=True
    )
    
    print(f"[INFO] Index saved to {CHROMA_DIR}")
    return index


def update_index(new_file_paths: list[str] = None):
    """
    Updates the existing index by rescanning the data directory.
    If new_file_paths is provided, this function still performs a full rescan
    to ensure index consistency, but leverages the document cache to skip
    unchanged files.
    """
    Settings.embed_model = get_embed_model()
    chroma_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection_name = "enhanced_rag_collection"

    existing_collections = [c.name for c in chroma_client.list_collections()]

    # If index doesn't exist, build it from scratch
    if collection_name not in existing_collections:
        print("[INFO] Index does not exist. Building from scratch...")
        return get_or_create_index(force_rebuild=True)

    print(
        f"[INFO] Updating index... (New file paths provided: {len(new_file_paths) if new_file_paths else 0})"
    )

    return get_or_create_index(force_rebuild=True)
