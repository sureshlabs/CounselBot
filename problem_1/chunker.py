"""
Chunking module for CounselBot.

Applies token-aware size limits as a second pass after structural splitting.
"""

import re
from transformers import AutoTokenizer


# Configuration
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_MAX_TOKENS = 256  # all-MiniLM-L6-v2 embeds at most 256 tokens; longer text would be truncated


class DocumentChunker:
    """
    Token-aware chunker for Markdown sections.
    """

    def __init__(self, max_tokens: int = CHUNK_MAX_TOKENS):
        """
        Initialize the chunker with a tokenizer.

        Args:
            max_tokens: Maximum tokens per chunk
        """
        self.tokenizer = AutoTokenizer.from_pretrained(EMBEDDING_MODEL)
        self.max_tokens = max_tokens

    def chunk_sections(self, sections: list[dict]) -> list[dict]:
        """
        Apply token-aware size limits to parsed sections/chunks.

        Acts as the second pass: structure-first splitting already happened
        in the parser; this enforces max_tokens on oversized pieces.

        Args:
            sections: List of section/chunk dicts with 'headings', 'content', 'element_type'

        Returns:
            List of chunk dicts within the token limit
        """
        chunks = []
        for section in sections:
            content = section["content"]
            headings = section["headings"]
            element_type = section.get("element_type", "text")

            # Check if content exceeds token limit
            token_count = len(self.tokenizer.encode(content))

            if token_count <= self.max_tokens:
                # Fits in one chunk
                chunks.append({
                    "headings": headings,
                    "content": content,
                    "element_type": element_type,
                })
            else:
                # Split into multiple chunks
                sub_chunks = self._split_by_tokens(content, headings, element_type)
                chunks.extend(sub_chunks)

        return chunks

    def _split_by_tokens(self, content: str, headings: list, element_type: str) -> list[dict]:
        """
        Split content into chunks respecting token limits.

        Tries to split at natural boundaries (paragraphs, sentences)
        rather than mid-sentence.
        """
        # Split by paragraphs first
        paragraphs = content.split("\n\n")
        chunks = []
        current_chunk = []
        current_tokens = 0

        for para in paragraphs:
            para_tokens = len(self.tokenizer.encode(para))

            # If this single paragraph exceeds the limit, split it further
            if para_tokens > self.max_tokens:
                # Save current chunk first
                if current_chunk:
                    chunks.append({
                        "headings": headings,
                        "content": "\n\n".join(current_chunk),
                        "element_type": element_type,
                    })
                    current_chunk = []
                    current_tokens = 0

                # Split the oversized paragraph
                para_chunks = self._split_paragraph(para, headings, element_type)
                chunks.extend(para_chunks)
                continue

            if current_tokens + para_tokens <= self.max_tokens:
                current_chunk.append(para)
                current_tokens += para_tokens
            else:
                # Save current chunk
                if current_chunk:
                    chunks.append({
                        "headings": headings,
                        "content": "\n\n".join(current_chunk),
                        "element_type": element_type,
                    })

                # Start new chunk
                current_chunk = [para]
                current_tokens = para_tokens

        # Save last chunk
        if current_chunk:
            chunks.append({
                "headings": headings,
                "content": "\n\n".join(current_chunk),
                "element_type": element_type,
            })

        return chunks

    def _split_paragraph(self, paragraph: str, headings: list, element_type: str) -> list[dict]:
        """
        Split a single oversized paragraph into chunks within token limit.

        Tries to split at sentence boundaries first, then words if needed.

        Args:
            paragraph: The paragraph text (exceeds max_tokens)
            headings: Parent headings to preserve
            element_type: Element type to preserve

        Returns:
            List of chunk dicts with preserved headings and element_type
        """
        # Split by sentence (., !, ?)
        sentences = re.split(r'(?<=[.!?])\s+', paragraph)

        chunks = []
        current_chunk = []
        current_tokens = 0

        for sent in sentences:
            sent_tokens = len(self.tokenizer.encode(sent))

            # If single sentence is still too long, split by words
            if sent_tokens > self.max_tokens:
                # Save current chunk first
                if current_chunk:
                    chunks.append({
                        "headings": headings,
                        "content": " ".join(current_chunk),
                        "element_type": element_type,
                    })
                    current_chunk = []
                    current_tokens = 0

                # Split by words
                word_chunks = self._split_by_words(sent, headings, element_type)
                chunks.extend(word_chunks)
                continue

            if current_tokens + sent_tokens <= self.max_tokens:
                current_chunk.append(sent)
                current_tokens += sent_tokens
            else:
                # Save current chunk
                if current_chunk:
                    chunks.append({
                        "headings": headings,
                        "content": " ".join(current_chunk),
                        "element_type": element_type,
                    })

                # Start new chunk
                current_chunk = [sent]
                current_tokens = sent_tokens

        # Save last chunk
        if current_chunk:
            chunks.append({
                "headings": headings,
                "content": " ".join(current_chunk),
                "element_type": element_type,
            })

        return chunks

    def _split_by_words(self, text: str, headings: list, element_type: str) -> list[dict]:
        """
        Split text by words to enforce token limit (last resort).

        Args:
            text: Text where even a single sentence exceeds max_tokens
            headings: Parent headings to preserve
            element_type: Element type to preserve

        Returns:
            List of word-level chunks
        """
        words = text.split()
        chunks = []
        current_chunk = []
        current_tokens = 0

        for word in words:
            word_tokens = len(self.tokenizer.encode(word))

            if current_tokens + word_tokens <= self.max_tokens:
                current_chunk.append(word)
                current_tokens += word_tokens
            else:
                # Save current chunk
                if current_chunk:
                    chunks.append({
                        "headings": headings,
                        "content": " ".join(current_chunk),
                        "element_type": element_type,
                    })

                # Start new chunk
                current_chunk = [word]
                current_tokens = word_tokens

        # Save last chunk
        if current_chunk:
            chunks.append({
                "headings": headings,
                "content": " ".join(current_chunk),
                "element_type": element_type,
            })

        return chunks
