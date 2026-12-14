# Component 1: Code Reading & Verification Order

Read the files in this order — it follows the data-flow dependency chain.
Each file owns exactly one pipeline stage.

## Pipeline mental model

```
file → parse (structure) → chunk (size) → metadata (identity) → list[chunks]
```

---

## 1. `ingestion.py` — the orchestrator

Start here to see the whole pipeline.

- `build_knowledge_base(dataset_root)`
  - Loads `manifest.json`
  - Builds `path → manifest_entry` lookup
  - Discovers files under `veridian_legal_dataset/documents/` recursively
  - Calls `parse_and_chunk_document()` per file, aggregates all chunks
- `parse_and_chunk_document(file_path, manifest_entry, chunker)`
  - Routes by `format`: `pdf` → `parse_pdf`, `md` → `parse_markdown`
  - Both return `[{headings, content, element_type}]`
  - `chunker.chunk_sections()` applies token-limit second pass
  - `build_chunk_dict()` attaches metadata

## 2. `parsers/document_parser.py` — file → structured dicts

- `parse_pdf(file_path)`
  - Docling `DocumentConverter` → `HybridChunker` (structure-first split, then token limit of 256 with the
    all-MiniLM-L6-v2 tokenizer, merging undersized sibling pieces)
  - Normalizes DocChunks to `{headings, content, element_type}` dicts
  - `_extract_docling_headings()` — reads `chunk.meta.headings`
  - `_pdf_element_type()` — reads `chunk.meta.doc_items[*].label.value`,
    returns `"table"` if any item is a table else `"text"`
- `parse_markdown(file_path)` → `_parse_markdown_structure(content)`
  - Heading stack (`current_headings`) mirrors `#`/`##`/`###` hierarchy
  - Code blocks tracked via ` ``` ` fences
  - Table state machine: `in_table` + `table_buffer`
    - `_is_table_separator()` detects `|---|` start rows
    - Header row popped from `current_content`
    - Rows buffered while lines contain `|`; flushed on first non-`|` line or EOF
  - Numbered clauses (`12.1`, `1.1.1`) become their own sections
- `_detect_element_type()` — infers `text`/`table`/`code`/`heading`/`clause` from content

## 3. `chunker.py` — dicts → token-limited chunks

- `DocumentChunker.__init__(max_tokens=256)` (all-MiniLM-L6-v2 embeds at most 256 tokens)
  - Loads `AutoTokenizer` for `sentence-transformers/all-MiniLM-L6-v2`
- `chunk_sections(sections)` — second pass enforcing token limit
  - Fits → pass through unchanged
  - Oversized → `_split_by_tokens()`
- `_split_by_tokens(content, headings, element_type)` — primary splitter
  - Splits on paragraph boundaries (`\n\n`)
  - If a single paragraph exceeds limit → `_split_paragraph()`
- `_split_paragraph(paragraph, headings, element_type)` — secondary splitter
  - Splits on sentence boundaries (`. ! ?`)
  - If a single sentence exceeds limit → `_split_by_words()`
- `_split_by_words(text, headings, element_type)` — tertiary fallback
  - Splits on word boundaries (last resort)
  - Guarantees strict max_tokens enforcement even for pathological text

## 4. `metadata.py` — chunks → final dicts with schema

- `build_chunk_dict(chunk_content, headings, manifest_entry, element_type)`
  - `chunk_text` = `"Heading > Subheading\n\n" + content` (breadcrumb for embedding)
  - `metadata` = 6 required fields, all sourced from `manifest_entry`:
    `source_document`, `collection`, `access_roles`, `matter_id`,
    `section_title` (last heading), `chunk_type`
- `_normalize_chunk_type()` — maps `clause` → `text`, etc.

## 5. `parsers/__init__.py`

Package exports only — `parse_pdf`, `parse_markdown`. Skip.

## 6. `test_ingestion.py` — run last to see it work

```powershell
cd problem_1
python test_ingestion.py
```

Expected output: `[OK]` per document with chunk counts,
summary by collection and chunk_type, sample chunk showing all fields.

---

## Quick reference: what each stage guarantees

| Stage | File | Guarantees |
|-------|------|-----------|
| Parse | `document_parser.py` | Structure preserved (headings, tables, clauses, code) |
| Chunk | `chunker.py` | Every chunk ≤ 256 tokens, split at paragraph boundaries |
| Metadata | `metadata.py` | Every chunk has 6-field schema + breadcrumb context |
| Orchestrate | `ingestion.py` | All 19 docs processed, manifest is source of truth |
