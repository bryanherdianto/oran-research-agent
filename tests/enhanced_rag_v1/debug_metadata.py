"""Debug script to inspect what metadata is actually stored in ChromaDB."""

import chromadb
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
CHROMA_DIR = SCRIPT_DIR / "chroma_db"


def inspect_metadata():
    """Print out the actual metadata keys and values stored in ChromaDB."""
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_collection("enhanced_rag_collection")

    # Get a sample of documents with their metadata
    results = collection.get(limit=5, include=["metadatas", "documents"])

    print("=" * 60)
    print("METADATA INSPECTION")
    print("=" * 60)

    for i, metadata in enumerate(results["metadatas"]):
        print(f"\n[Chunk {i + 1}]")
        print(f"  Metadata keys: {list(metadata.keys())}")
        for key, value in metadata.items():
            print(f"    {key}: {repr(value)}")

    print("\n" + "=" * 60)
    print("UNIQUE METADATA VALUES")
    print("=" * 60)

    # Get all documents to find unique values
    all_results = collection.get(include=["metadatas"])

    # Collect unique values for key fields
    file_names = set()
    page_labels = set()
    all_keys = set()

    for metadata in all_results["metadatas"]:
        all_keys.update(metadata.keys())
        if "file_name" in metadata:
            file_names.add(metadata["file_name"])
        if "source_file" in metadata:
            file_names.add(f"(source_file) {metadata['source_file']}")
        if "page_label" in metadata:
            page_labels.add(metadata["page_label"])
        if "page" in metadata:
            page_labels.add(f"(page) {metadata['page']}")

    print(f"\nAll metadata keys found: {sorted(all_keys)}")
    print(f"\nUnique file names: {sorted(file_names)}")
    print(f"\nUnique page labels: {sorted(page_labels, key=lambda x: str(x))}")


if __name__ == "__main__":
    inspect_metadata()
