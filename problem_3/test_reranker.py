"""
Test script for CounselBot Component 3: Reranking
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from problem_3.reranker import Reranker, rerank_documents
from langchain_core.documents import Document


def test_reranker_init():
    """Test reranker initialization."""
    print("=" * 60)
    print("TEST: Reranker Initialization")
    print("=" * 60)

    try:
        reranker = Reranker()
        print(f"OK: Reranker initialized")
        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False


def test_reranking():
    """Test reranking with sample documents."""
    print("\n" + "=" * 60)
    print("TEST: Reranking")
    print("=" * 60)

    try:
        # Create test documents
        docs = [
            Document(
                page_content="The limitation of liability is 12 months of fees.",
                metadata={"source": "contract.pdf"}
            ),
            Document(
                page_content="Data protection requires encryption of all user data.",
                metadata={"source": "policy.pdf"}
            ),
            Document(
                page_content="Contract renewal requires 30 days notice.",
                metadata={"source": "msa.pdf"}
            ),
            Document(
                page_content="Limitation of liability does not apply to fraud.",
                metadata={"source": "contract.pdf"}
            ),
        ]

        query = "What is the limitation of liability?"

        reranker = Reranker()
        reranked = reranker.rerank(query, docs, top_k=2)

        print(f"OK: Reranked {len(docs)} -> {len(reranked)} documents")
        print(f"Top result: {reranked[0].metadata['source']}")
        print(f"Content: {reranked[0].page_content}")

        return True
    except Exception as e:
        print(f"FAIL: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_convenience_function():
    """Test the convenience wrapper function."""
    print("\n" + "=" * 60)
    print("TEST: Convenience Function")
    print("=" * 60)

    try:
        docs = [
            Document(page_content="Test content A", metadata={"source": "A"}),
            Document(page_content="Test content B", metadata={"source": "B"}),
        ]

        result = rerank_documents("query", docs, top_k=1)
        print(f"OK: Convenience function returned {len(result)} documents")

        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False


def main():
    print("=" * 60)
    print("CounselBot Component 3: Reranking Tests")
    print("=" * 60)

    results = []
    results.append(("Reranker Init", test_reranker_init()))
    results.append(("Reranking", test_reranking()))
    results.append(("Convenience Function", test_convenience_function()))

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")


if __name__ == "__main__":
    main()
