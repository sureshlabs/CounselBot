"""
CounselBot Component 3: Reranking

Cross-encoder reranking for improved retrieval quality.
"""

# type: ignore
# pyright: reportMissingImports=false

from functools import lru_cache

from sentence_transformers import CrossEncoder
from typing import List
from langchain_core.documents import Document


# Configuration
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
TOP_K_RERANK = 3  # Number of results to keep after reranking (per PDF: top-3)


class Reranker:
    """
    Cross-encoder reranker for document retrieval.
    """

    def __init__(self, model_name: str = RERANKER_MODEL):
        """
        Initialize the reranker.

        Args:
            model_name: Cross-encoder model name
        """
        self.model = CrossEncoder(model_name)

    def rerank(
        self,
        query: str,
        documents: List[Document],
        top_k: int = TOP_K_RERANK,
    ) -> List[Document]:
        """
        Rerank documents based on relevance to query.

        Args:
            query: User's question
            documents: List of retrieved documents
            top_k: Number of top results to return

        Returns:
            Reranked list of documents
        """
        if not documents:
            return []

        # Prepare pairs for cross-encoder
        pairs = [(query, doc.page_content) for doc in documents]

        # Get relevance scores
        scores = self.model.predict(pairs)

        # Sort by score (descending)
        scored_docs = list(zip(documents, scores))
        scored_docs.sort(key=lambda x: x[1], reverse=True)

        # Return top_k documents, keeping the score for relevance gating downstream
        reranked = []
        for doc, score in scored_docs[:top_k]:
            doc.metadata["rerank_score"] = float(score)
            reranked.append(doc)

        # Log scores for debugging
        print(f"Reranking: {len(documents)} -> {len(reranked)} documents")
        for i, (doc, score) in enumerate(scored_docs[:top_k]):
            print(f"  [{i+1}] score={score:.4f} source={doc.metadata.get('source_document', 'N/A')}")

        return reranked


@lru_cache(maxsize=1)
def _get_reranker() -> Reranker:
    return Reranker()


def rerank_documents(
    query: str,
    documents: List[Document],
    top_k: int = TOP_K_RERANK,
) -> List[Document]:
    """
    Convenience function to rerank documents.

    Args:
        query: User's question
        documents: List of retrieved documents
        top_k: Number of top results to return

    Returns:
        Reranked list of documents
    """
    return _get_reranker().rerank(query, documents, top_k)
