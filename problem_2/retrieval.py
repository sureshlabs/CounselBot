"""
CounselBot Component 2: Hybrid RAG Retrieval

Main retrieval interface with access control.
"""

try:
    from .vector_store import hybrid_retrieve, index_chunks
except ImportError:  # imported as a top-level module (problem_2 on sys.path)
    from vector_store import hybrid_retrieve, index_chunks

def retrieve_documents(
    query: str,
    user_role: str,
    user_matters: list[str],
    top_k: int = 10,
) -> dict:
    """
    Retrieve relevant documents for a user query.

    Args:
        query: User's question
        user_role: User's role from JWT token
        user_matters: User's matter assignments from JWT token
        top_k: Number of results to return

    Returns:
        Dict with 'documents', 'sources', 'status'
    """
    try:
        # Perform hybrid retrieval with access filter
        results = hybrid_retrieve(
            query=query,
            role=user_role,
            matters=user_matters,
            top_k=top_k,
        )

        if not results:
            return {
                "documents": [],
                "sources": [],
                "status": "no_accessible_results",
                "message": "No relevant documents found for your query."
            }

        # Extract sources for citation
        sources = []
        for doc in results:
            sources.append({
                "source_document": doc.metadata.get("source_document", ""),
                "section_title": doc.metadata.get("section_title", ""),
                "collection": doc.metadata.get("collection", ""),
            })

        return {
            "documents": results,
            "sources": sources,
            "status": "ok",
        }

    except Exception as e:
        return {
            "documents": [],
            "sources": [],
            "status": "error",
            "message": f"Retrieval error: {str(e)}"
        }


def build_knowledge_base_and_index(chunks: list[dict]):
    """
    Build knowledge base from Component 1 and index into Qdrant.

    Args:
        chunks: List of chunk dicts from problem_1/ingestion.py
    """
    print("Indexing chunks into Qdrant...")
    vectorstore = index_chunks(chunks)
    print(f"Indexed {len(chunks)} chunks successfully")
    return vectorstore
