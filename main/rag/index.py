import hashlib
import json
import os
import re
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import chromadb
import docx2txt
import pymupdf
import pymupdf4llm
from llama_index.core import Settings, VectorStoreIndex
from llama_index.core.schema import TextNode
from llama_index.vector_stores.chroma import ChromaVectorStore

# Relative imports for package structure
from .job import IndexingStopped, get_job
from .llm import EMBED_MODEL, describe_image, get_embed_model, get_llm

# Directory paths
SCRIPT_DIR = Path(__file__).parent
DATA_DIR = SCRIPT_DIR / "data"
CHROMA_DIR = SCRIPT_DIR / "chroma_db"
IMG_DIR = SCRIPT_DIR / "extracted_images"
CACHE_DIR = SCRIPT_DIR / "cache"

# Ensure directories exist
os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

DOC_CACHE_PATH = CACHE_DIR / "doc_cache.json"
IMG_CACHE_PATH = CACHE_DIR / "image_cache.json"

SUPPORTED_SUFFIXES = {".pdf", ".docx", ".md"}

# Chunk size limit (in characters) for splitting large sections
CHUNK_SIZE = 800
CHUNK_OVERLAP = 50

# Chunks written per step, so an interrupted build resumes close to where it stopped
WRITE_BATCH = 100

# PDF pages are rendered at 150 dpi, so this is about 17 mm
MIN_IMAGE_PX = 100
CAPTION_WORKERS = 6
CAPTION_PROMPT = (
    "Describe this technical diagram in detail. "
    "If it is a table or chart, transcribe the data."
)

# One collection per embedding model, because their vectors are not comparable
COLLECTION_NAME = "docs-" + re.sub(r"[^a-zA-Z0-9]+", "-", EMBED_MODEL).strip("-")

_lock = threading.Lock()
_index = None
_synced_files = None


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
    # Write to a temporary file first, so quitting midway cannot corrupt the cache
    temp_path = f"{path}.tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(temp_path, path)


def caption_images(image_paths, img_cache, doc_name, job):
    """
    Captions diagrams with Gemini, several at a time, and returns {path: caption}.
    Each caption is cached as it arrives, so stopping early loses none of them.
    """
    hashes = {path: get_file_hash(path) for path in image_paths}
    # An image that appears more than once is only captioned once
    pending = {
        img_hash: path for path, img_hash in hashes.items() if img_hash not in img_cache
    }

    pool = ThreadPoolExecutor(max_workers=CAPTION_WORKERS)
    try:
        futures = {
            pool.submit(describe_image, str(path), CAPTION_PROMPT): img_hash
            for img_hash, path in pending.items()
        }
        if futures:
            job.report(f"Captioning {len(futures)} image(s) in {doc_name}")
        for done, future in enumerate(as_completed(futures), start=1):
            try:
                img_cache[futures[future]] = future.result()
                save_json_cache(IMG_CACHE_PATH, img_cache)
            except Exception as e:
                print(f"[WARN] Failed to caption an image in {doc_name}: {e}")
                if getattr(e, "code", None) == 429:
                    job.caption_images = False
                    job.report("Gemini quota reached, continuing without captions")
                    break
            job.report(f"Captioned image {done} of {len(futures)} in {doc_name}")
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    return {
        path: img_cache[img_hash]
        for path, img_hash in hashes.items()
        if img_hash in img_cache
    }


def is_diagram(image_path):
    """Filters by size. Small images are mostly equations, too many to caption one by one."""
    image = pymupdf.Pixmap(str(image_path))
    return min(image.width, image.height) >= MIN_IMAGE_PX


def image_dir(rel_path):
    """Returns the folder for images extracted from one document."""
    return IMG_DIR / re.sub(r"[^\w-]", "_", rel_path)


def delete_document(rel_path):
    """
    Deletes a document and its extracted images. Its text leaves the cache and the
    index on the next sync. Raises FileNotFoundError if it is not in the library.
    """
    # Comparing with the scanned paths also keeps deletion inside the data directory
    if rel_path not in scan_files():
        raise FileNotFoundError(rel_path)
    (DATA_DIR / rel_path).unlink()
    shutil.rmtree(image_dir(rel_path), ignore_errors=True)


def parse_pdf(file_path, rel_path, img_cache, job):
    """Converts a PDF to Markdown. Images become captions if the job asks for them."""
    doc_img_dir = image_dir(rel_path)
    if doc_img_dir.exists():
        shutil.rmtree(doc_img_dir)
    os.makedirs(doc_img_dir)

    text = pymupdf4llm.to_markdown(
        str(file_path),
        write_images=True,
        image_path=str(doc_img_dir),
        image_format="png",
    )

    job.check()

    links = {
        link: doc_img_dir / Path(link).name
        for link in re.findall(r"!\[.*?\]\((.*?\.png)\)", text)
    }
    links = {link: path for link, path in links.items() if path.exists()}
    diagrams = [path for path in links.values() if is_diagram(path)]

    captions = {}
    if job.caption_images:
        captions = caption_images(diagrams, img_cache, file_path.name, job)

    for link, path in links.items():
        caption = captions.get(path)
        replacement = f"\n**[IMAGE DIAGRAM: {caption}]**\n" if caption else ""
        text = text.replace(f"![]({link})", replacement)
        text = text.replace(f"![Image]({link})", replacement)

    return text


def build_metadata(rel_path):
    """Derives source metadata from the crawler folder, falling back to the filename."""
    fname = Path(rel_path).name
    fname_lower = fname.lower()
    folder = Path(rel_path).parts[0].lower()

    source_org = "Unknown"
    doc_type = "uncategorized"
    doc_id = fname

    if folder == "arxiv" or "arxiv" in fname_lower or re.match(r"\d{4}\.\d{4,5}", fname):
        source_org, doc_type = "ArXiv", "academic_paper"
    elif folder == "openalex" or fname_lower.startswith("openalex"):
        source_org, doc_type = "OpenAlex", "academic_paper"
    elif folder == "oran" or "o-ran" in fname_lower or "oran" in fname_lower:
        source_org, doc_type = "O-RAN", "technical_spec"
    elif folder == "oai":
        source_org, doc_type = "OAI", "documentation"
    elif (
        folder == "3gpp"
        or "3gpp" in fname_lower
        or re.match(r"(ts ?)?\d{2}\.?\d{3}\b", fname_lower)
    ):
        source_org, doc_type = "3GPP", "technical_spec"
        spec_match = re.search(r"(\d{2})\.?(\d{3})", fname)
        if spec_match:
            doc_id = f"TS {spec_match.group(1)}.{spec_match.group(2)}"
    elif "ieee" in fname_lower:
        source_org, doc_type = "IEEE", "academic_paper"
    elif "acm" in fname_lower:
        source_org, doc_type = "ACM", "academic_paper"

    year_match = re.search(r"(?<!\d)20[12]\d(?!\d)", fname)
    version_match = re.search(r"v\d+(\.\d+)+|Rel-\d+", fname, re.IGNORECASE)

    return {
        "source_file": fname,
        "source_org": source_org,
        "doc_id": doc_id,
        "doc_type": doc_type,
        "version": version_match.group(0) if version_match else "unknown",
        "publish_year": year_match.group(0) if year_match else "unknown",
    }


def load_text(rel_path, doc_cache, img_cache, job, position):
    """Returns a document's text, parsing it only if it is new or has changed."""
    file_path = DATA_DIR / rel_path
    file_hash = get_file_hash(file_path)

    cached = doc_cache.get(rel_path)
    if cached and cached["hash"] == file_hash:
        return cached["text"]

    job.report(f"Reading {file_path.name} ({position})")
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        text = parse_pdf(file_path, rel_path, img_cache, job)
    elif suffix == ".docx":
        text = docx2txt.process(str(file_path))
    else:
        text = file_path.read_text(encoding="utf-8")

    doc_cache[rel_path] = {"hash": file_hash, "text": text}
    save_json_cache(DOC_CACHE_PATH, doc_cache)
    return text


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
                row_end = row_start + max(chunk_size - header_size, chunk_size // 4)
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


def chunk_document(rel_path, text):
    """
    Splits a document by Markdown headers, then by size.
    IDs depend only on path, position and content, so an unchanged chunk keeps its ID.
    """
    # parts = [preamble, header 1, body 1, header 2, body 2, ...]
    parts = re.split(r"(?m)^(#{1,3} .*)$", text)
    sections = [(None, parts[0])]
    for header, body in zip(parts[1::2], parts[2::2]):
        sections.append((header.strip("# ").strip(), header + "\n" + body))

    base_meta = build_metadata(rel_path)
    nodes = []
    for title, section in sections:
        section = section.strip()
        if not section:
            continue

        chunks = split_section_smart(section, CHUNK_SIZE, CHUNK_OVERLAP)
        for i, chunk in enumerate(chunks):
            meta = base_meta.copy()
            if title:
                meta["section_title"] = title
            if len(chunks) > 1:
                meta["chunk_index"] = i + 1
                meta["total_chunks"] = len(chunks)

            key = json.dumps([rel_path, len(nodes), chunk, meta], sort_keys=True)
            node_id = hashlib.sha256(key.encode()).hexdigest()
            nodes.append(TextNode(id_=node_id, text=chunk, metadata=meta))
    return nodes


def scan_files():
    """Maps each supported file in the data directory to its modification time and size."""
    files = {}
    for path in sorted(DATA_DIR.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
            stat = path.stat()
            files[path.relative_to(DATA_DIR).as_posix()] = (
                stat.st_mtime_ns,
                stat.st_size,
            )
    return files


def load_nodes(files, reparse, job):
    """Loads and chunks every file. Files that cannot be read are skipped."""
    doc_cache = {} if reparse else load_json_cache(DOC_CACHE_PATH)
    img_cache = load_json_cache(IMG_CACHE_PATH)

    deleted = doc_cache.keys() - files.keys()
    if deleted:
        for rel_path in deleted:
            del doc_cache[rel_path]
        save_json_cache(DOC_CACHE_PATH, doc_cache)

    nodes = []
    for number, rel_path in enumerate(files, start=1):
        try:
            position = f"{number} of {len(files)}"
            text = load_text(rel_path, doc_cache, img_cache, job, position)
        except IndexingStopped:
            raise
        except Exception as e:
            print(f"[WARN] Skipping {rel_path}: {e}")
            continue
        nodes.extend(chunk_document(rel_path, text))
    return nodes


def get_index(force_rebuild: bool = False) -> VectorStoreIndex:
    """
    Returns the index after bringing it in line with the data directory.

    Only chunks missing from the index are embedded, and chunks whose file was
    changed or removed are deleted. If no file changed since the last call, the
    index is returned as is. Progress and cancellation go through the current job.

    Args:
        force_rebuild: Parse every file again and embed everything from scratch.
    """
    global _index, _synced_files
    job = get_job()

    with _lock:
        job.check()
        files = scan_files()
        if _index is not None and files == _synced_files and not force_rebuild:
            return _index

        Settings.llm = get_llm()
        Settings.embed_model = get_embed_model()

        print(f"[INFO] Syncing index with {len(files)} file(s)...")
        nodes = load_nodes(files, force_rebuild, job)

        client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        if force_rebuild and COLLECTION_NAME in [
            c.name for c in client.list_collections()
        ]:
            _index = None
            client.delete_collection(COLLECTION_NAME)
        collection = client.get_or_create_collection(COLLECTION_NAME)
        index = VectorStoreIndex.from_vector_store(
            ChromaVectorStore(chroma_collection=collection)
        )

        existing = set(collection.get(include=[])["ids"])
        stale = list(existing - {node.node_id for node in nodes})
        missing = [node for node in nodes if node.node_id not in existing]
        print(f"[INFO] {len(missing)} chunk(s) to add, {len(stale)} to remove.")

        for i in range(0, len(missing), WRITE_BATCH):
            job.report(f"Indexing chunk {i + 1} of {len(missing)}")
            index.insert_nodes(missing[i : i + WRITE_BATCH])
        for i in range(0, len(stale), WRITE_BATCH):
            collection.delete(ids=stale[i : i + WRITE_BATCH])

        _index, _synced_files = index, files
        return index
