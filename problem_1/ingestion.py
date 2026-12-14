"""
CounselBot Component 1: Document Ingestion

Orchestrates the full ingestion pipeline:
1. Discovers all documents under documents/
2. Loads manifest.json for metadata
3. Parses each document (PDF or Markdown) with structural awareness
4. Chunks hierarchically with token-aware limits
5. Attaches full metadata schema to every chunk
6. Returns flat list of all chunks ready for embedding + storage
"""

import json
from pathlib import Path

from parsers import parse_pdf, parse_markdown
from chunker import DocumentChunker
from metadata import build_chunk_dict


def build_knowledge_base(dataset_root: str) -> list[dict]:
    """
    Build the complete knowledge base from all documents.

    Args:
        dataset_root: Path to veridian_legal_dataset/

    Returns:
        List of all chunks with full metadata
    """
    dataset_path = Path(dataset_root)

    # Step 1: Load manifest
    manifest_path = dataset_path / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"manifest.json not found at {manifest_path}")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    # Build lookup: path -> manifest_entry
    manifest_lookup = {entry["path"]: entry for entry in manifest}

    # Step 2: Recursively discover all files under documents/
    # Documents are under veridian_legal_dataset/documents/
    documents_dir = dataset_path / "veridian_legal_dataset" / "documents"
    if not documents_dir.exists():
        raise FileNotFoundError(f"documents/ directory not found at {documents_dir}")

    # Step 3: Parse and chunk each document
    all_chunks = []
    chunker = DocumentChunker()  # Initialize once for all documents

    for file_path in documents_dir.rglob("*"):
        if not file_path.is_file():
            continue

        # Skip hidden files and non-PDF/MD files
        if file_path.name.startswith("."):
            continue
        if file_path.suffix.lower() not in [".pdf", ".md"]:
            continue

        # Get relative path for manifest lookup
        # Manifest paths are relative to veridian_legal_dataset/
        dataset_base = dataset_path / "veridian_legal_dataset"
        rel_path = file_path.relative_to(dataset_base).as_posix()

        # Find manifest entry
        manifest_entry = manifest_lookup.get(rel_path)
        if not manifest_entry:
            print(f"  [WARN] No manifest entry for {rel_path}, skipping")
            continue

        # Parse and chunk this document
        try:
            doc_chunks = parse_and_chunk_document(
                str(file_path), manifest_entry, chunker
            )
            all_chunks.extend(doc_chunks)
            print(f"  [OK] {rel_path}: {len(doc_chunks)} chunks")
        except Exception as e:
            print(f"  [FAIL] {rel_path}: {e}")
            continue

    print(f"\n[SUMMARY] Total chunks: {len(all_chunks)}")
    return all_chunks


def parse_and_chunk_document(
    file_path: str,
    manifest_entry: dict,
    chunker: DocumentChunker,
) -> list[dict]:
    """
    Parse a single document and return chunks with metadata.

    Args:
        file_path: Absolute path to the file
        manifest_entry: Manifest entry with collection, access_roles, matter_id
        chunker: DocumentChunker instance

    Returns:
        List of chunk dicts with 'headings', 'content', 'chunk_text', 'metadata'
    """
    file_format = manifest_entry.get("format", "").lower()
    chunks = []

    # Both parsers return dicts with 'headings', 'content', 'element_type'.
    # PDF chunks are pre-split by HierarchicalChunker; Markdown sections
    # are raw sections. chunk_sections() applies the token-limit second pass.
    if file_format == "pdf":
        parsed = parse_pdf(file_path)
    elif file_format == "md":
        parsed = parse_markdown(file_path)
    else:
        raise ValueError(f"Unsupported format: {file_format}")

    for chunk in chunker.chunk_sections(parsed):
        chunks.append(build_chunk_dict(
            chunk_content=chunk["content"],
            headings=chunk["headings"],
            manifest_entry=manifest_entry,
            element_type=chunk.get("element_type", "text"),
        ))

    return chunks
