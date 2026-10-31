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

from llm import get_llm, get_embed_model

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
    pdf_files = list(DATA_DIR.glob("*.pdf"))

    doc_cache = load_json_cache(DOC_CACHE_PATH)
    img_cache = load_json_cache(IMG_CACHE_PATH)

    print(
        f"[INFO] Found {len(pdf_files)} PDF file(s). Starting Incremental ingestion..."
    )

    for pdf_path in pdf_files:
        pdf_hash = get_file_hash(pdf_path)
        fname = pdf_path.name

        # Check if we have this exact version of the doc cached
        if fname in doc_cache and doc_cache[fname]["hash"] == pdf_hash:
            print(f"  - Loading cached document: {fname}")
            cached_data = doc_cache[fname]
            final_text = cached_data["text"]
            meta = cached_data["metadata"]
            # Fall through to section splitting below (don't continue)
        else:
            print(f"  - Processing new or changed: {fname}")

            # Convert PDF to Markdown and extract images
            doc_img_dir = IMG_DIR / fname.replace(".", "_")
            if os.path.exists(doc_img_dir):
                shutil.rmtree(doc_img_dir)
            os.makedirs(doc_img_dir)

            md_text = pymupdf4llm.to_markdown(
                str(pdf_path),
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
                    description = get_image_description(full_img_path, img_cache)
                    replacement = f"\n**[IMAGE DIAGRAM: {description}]**\n"

                    # Match various markdown image formats
                    final_text = final_text.replace(f"![]({img_rel_path})", replacement)
                    final_text = final_text.replace(
                        f"![Image]({img_rel_path})", replacement
                    )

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
        print("[INFO] Loading existing index...")
        chroma_collection = chroma_client.get_collection(collection_name)
        vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
        return VectorStoreIndex.from_vector_store(vector_store)

    print("[INFO] Building new index (Multimodal & Hybrid compatible)...")
    if collection_exists:
        chroma_client.delete_collection(collection_name)

    chroma_collection = chroma_client.create_collection(collection_name)
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    documents = load_documents_with_smart_parsing()

    # Use MarkdownNodeParser followed by TokenTextSplitter to ensure chunks fit context window
    pipeline = IngestionPipeline(
        transformations=[
            MarkdownNodeParser(),
            TokenTextSplitter(
                chunk_size=512, chunk_overlap=50
            ),  # TokenTextSplitter adhere to token limits, as opposed to SentenceSplitter
            get_embed_model(),
        ]
    )

    # Check for any massive documents
    for i, doc in enumerate(documents):
        if len(doc.text) > 8000:
            print(
                f"[DEBUG] Found huge doc {i} ({doc.metadata['source_file']}): {len(doc.text)} chars"
            )

    nodes = pipeline.run(documents=documents)
    print(f"[INFO] Created {len(nodes)} chunks.")

    index = VectorStoreIndex(nodes=nodes, storage_context=storage_context)
    print(f"[INFO] Index saved to {CHROMA_DIR}")
    return index
