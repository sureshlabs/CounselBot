"""
Metadata handling for CounselBot chunks.

Builds the full metadata schema required for access control:
- source_document
- collection
- access_roles
- matter_id
- section_title
- chunk_type
"""

# Required metadata fields per assignment spec
REQUIRED_METADATA_FIELDS = [
    "source_document",
    "collection",
    "access_roles",
    "matter_id",
    "section_title",
    "chunk_type",
]


def build_chunk_dict(
    chunk_content: str,
    headings: list[str],
    manifest_entry: dict,
    element_type: str = "text",
) -> dict:
    """
    Build a standardized chunk dict with full metadata.

    Args:
        chunk_content: Raw chunk content (without breadcrumb)
        headings: List of parent headings for breadcrumb
        manifest_entry: Manifest entry with collection, access_roles, matter_id
        element_type: Type of element ('text', 'table', 'heading', 'code', 'clause')

    Returns:
        Dict with 'headings', 'content', 'chunk_text', 'metadata'
    """
    # Build breadcrumb for embedding context
    breadcrumb = " > ".join(headings) if headings else ""
    chunk_text = f"{breadcrumb}\n\n{chunk_content}" if breadcrumb else chunk_content

    # Section title is the most specific (last) heading
    section_title = headings[-1] if headings else manifest_entry.get("source_document", "")

    # Build metadata from manifest
    metadata = {
        "source_document": manifest_entry.get("source_document", ""),
        "collection": manifest_entry.get("collection", ""),
        "access_roles": manifest_entry.get("access_roles", []),
        "matter_id": manifest_entry.get("matter_id", "NONE"),
        "section_title": section_title,
        "chunk_type": _normalize_chunk_type(element_type),
    }

    return {
        "headings": headings,
        "content": chunk_content,
        "chunk_text": chunk_text,  # This is what gets embedded
        "metadata": metadata,
    }


def _normalize_chunk_type(element_type: str) -> str:
    """
    Normalize element type to one of: 'text', 'table', 'heading', 'code'

    Args:
        element_type: Raw element type from parser

    Returns:
        Normalized chunk_type
    """
    type_mapping = {
        "text": "text",
        "table": "table",
        "heading": "heading",
        "code": "code",
        "clause": "text",  # Clauses are treated as text
    }
    return type_mapping.get(element_type, "text")
