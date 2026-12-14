"""
PDF and Markdown document parsers for CounselBot.

PDF: Uses Docling to preserve structure (headings, tables, clauses).
Markdown: Custom parser that preserves headings, tables, code blocks, numbered clauses.
"""

import re

from docling.document_converter import DocumentConverter
from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
from transformers import AutoTokenizer

# Same tokenizer as the dense embedding model, so chunk sizes match what gets embedded.
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_MAX_TOKENS = 256  # all-MiniLM-L6-v2 embeds at most 256 tokens; longer text would be truncated


def parse_pdf(file_path: str) -> list[dict]:
    """
    Parse a PDF using Docling with structural awareness.

    Args:
        file_path: Path to the PDF file

    Returns:
        List of dicts with 'headings', 'content', 'element_type'
        (same shape as parse_markdown output)
    """
    converter = DocumentConverter()
    result = converter.convert(file_path)
    doc = result.document

    # HybridChunker: splits along the document structure first (section -> clause / table),
    # then applies token-aware size limits and merges undersized sibling pieces.
    chunker = HybridChunker(
        tokenizer=HuggingFaceTokenizer(
            tokenizer=AutoTokenizer.from_pretrained(EMBEDDING_MODEL),
            max_tokens=CHUNK_MAX_TOKENS,
        ),
    )
    doc_chunks = list(chunker.chunk(doc))

    # Normalize DocChunks to the same dict shape as Markdown sections
    return [
        {
            "headings": _extract_docling_headings(chunk),
            "content": chunk.text if hasattr(chunk, "text") else str(chunk),
            "element_type": _pdf_element_type(chunk),
        }
        for chunk in doc_chunks
    ]


def _extract_docling_headings(chunk) -> list[str]:
    """Extract heading path from a Docling chunk's metadata."""
    meta = getattr(chunk, "meta", None)
    headings = getattr(meta, "headings", None)
    return list(headings) if headings else []


def _pdf_element_type(chunk) -> str:
    """
    Detect element type from Docling chunk's doc_items labels.

    Verified across all 17 dataset PDFs: only 'text', 'table',
    and 'list_item' labels occur. 'list_item' normalizes to 'text'.

    Returns: 'table' if the chunk contains table items, else 'text'
    """
    meta = getattr(chunk, "meta", None)
    doc_items = getattr(meta, "doc_items", None) or []

    for item in doc_items:
        label = getattr(item, "label", None)
        label_value = getattr(label, "value", str(label)).lower()
        if label_value == "table":
            return "table"

    return "text"


def parse_markdown(file_path: str) -> list[dict]:
    """
    Parse a Markdown file into structured sections.

    Preserves:
    - Heading hierarchy (# ## ### etc.)
    - Tables (| ... |)
    - Code blocks (``` ... ```)
    - Numbered clauses (1.1, 1.2, etc.)
    - Fenced clause blocks

    Args:
        file_path: Path to the Markdown file

    Returns:
        List of dicts with 'headings', 'content', 'element_type'
    """
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    return _parse_markdown_structure(content)


def _parse_markdown_structure(content: str) -> list[dict]:
    """
    Parse Markdown content into structured sections.

    Returns list of dicts with:
    - headings: list of parent headings
    - content: raw text content
    - element_type: 'text', 'table', 'code', 'heading', 'clause'
    """
    lines = content.split("\n")
    sections = []
    current_headings = []
    current_content = []
    in_code_block = False
    in_table = False
    table_buffer = []

    for line in lines:
        stripped = line.strip()

        # Inside a table: buffer | lines, end on first non-|
        if in_table:
            if "|" in stripped:
                table_buffer.append(line)
                continue
            # Non-table line ends the table; flush, then process line normally
            sections.append({
                "headings": current_headings.copy(),
                "content": "\n".join(table_buffer).strip(),
                "element_type": "table"
            })
            table_buffer = []
            in_table = False

        # Track code blocks
        if stripped.startswith("```"):
            in_code_block = not in_code_block
            current_content.append(line)
            continue

        if in_code_block:
            current_content.append(line)
            continue

        # Check for heading
        heading_match = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if heading_match:
            # Save previous section
            if current_content:
                sections.append({
                    "headings": current_headings.copy(),
                    "content": "\n".join(current_content).strip(),
                    "element_type": _detect_element_type("\n".join(current_content))
                })

            # Update heading stack
            level = len(heading_match.group(1))
            title = heading_match.group(2).strip()

            while len(current_headings) >= level:
                current_headings.pop()
            current_headings.append(title)

            current_content = [line]
            continue

        # Table separator (e.g. |---|---|) marks table start.
        # The header row is the | line just before it (last in current_content).
        if not in_table and _is_table_separator(stripped):
            header = None
            if current_content and "|" in current_content[-1]:
                header = current_content.pop()
            # Save any preceding text first to preserve ordering
            if current_content:
                sections.append({
                    "headings": current_headings.copy(),
                    "content": "\n".join(current_content).strip(),
                    "element_type": _detect_element_type("\n".join(current_content))
                })
                current_content = []
            table_buffer = ([header] if header else []) + [line]
            in_table = True
            continue

        # Check for numbered clause (e.g., "12.1", "12.2", "1.1.1")
        clause_match = re.match(r"^(\d+(?:\.\d+)+)\s+(.+)$", stripped)
        if clause_match:
            # Save previous section
            if current_content:
                sections.append({
                    "headings": current_headings.copy(),
                    "content": "\n".join(current_content).strip(),
                    "element_type": _detect_element_type("\n".join(current_content))
                })

            # Add clause as new section
            clause_num = clause_match.group(1)
            clause_text = clause_match.group(2)
            current_content = [f"{clause_num} {clause_text}"]
            continue

        current_content.append(line)

    # Flush trailing table (table at EOF with no following line)
    if in_table and table_buffer:
        sections.append({
            "headings": current_headings.copy(),
            "content": "\n".join(table_buffer).strip(),
            "element_type": "table"
        })

    # Save last section
    if current_content:
        sections.append({
            "headings": current_headings.copy(),
            "content": "\n".join(current_content).strip(),
            "element_type": _detect_element_type("\n".join(current_content))
        })

    return sections


def _is_table_separator(stripped: str) -> bool:
    """
    Check if a line is a Markdown table separator row.

    Matches: |---|---|, | --- | --- |, |:--|--:|, ---|---
    """
    return (
        "|" in stripped
        and "-" in stripped
        and all(c in "|-: " for c in stripped)
    )


def _detect_element_type(content: str) -> str:
    """
    Detect the primary element type in content.

    Returns: 'text', 'table', 'code', 'heading', 'clause'
    """
    stripped = content.strip()

    # Check for code block
    if "```" in content:
        return "code"

    # Check for table (Markdown table syntax)
    if "|" in content and ("---" in content or "===" in content):
        return "table"

    # Check for numbered clause at start
    if re.match(r"^\d+(?:\.\d+)+\s+", stripped):
        return "clause"

    # Check if primarily a heading (short, no sentence punctuation)
    if len(stripped) < 100:
        sentence_endings = sum(1 for p in [".", "!", "?"] if p in stripped)
        if sentence_endings == 0:
            return "heading"

    return "text"
