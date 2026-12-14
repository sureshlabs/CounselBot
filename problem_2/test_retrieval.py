"""
Test script for CounselBot Component 2: Hybrid RAG (Vector Store & Retrieval)
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from problem_2.vector_store import (
    initialize_qdrant,
    create_collection,
    get_dense_embeddings,
    get_sparse_embeddings,
    build_access_filter,
)
from problem_2.retrieval import retrieve_documents


def test_qdrant_init():
    """Test Qdrant client initialization."""
    print("=" * 60)
    print("TEST: Qdrant Initialization")
    print("=" * 60)

    try:
        client = initialize_qdrant()
        print(f"OK: Qdrant client initialized at local storage")
        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False


def test_collection_creation():
    """Test collection creation with dense + sparse vectors."""
    print("\n" + "=" * 60)
    print("TEST: Collection Creation")
    print("=" * 60)

    try:
        client = initialize_qdrant()
        create_collection(client, "test_collection")
        print("OK: Collection created with dense + sparse vector config")
        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False


def test_access_filter():
    """Test access filter construction."""
    print("\n" + "=" * 60)
    print("TEST: Access Filter Construction")
    print("=" * 60)

    try:
        # Test general_counsel with *
        filter_gc = build_access_filter("general_counsel", ["*"])
        print(f"OK: general_counsel with *: {filter_gc}")

        # Test corporate_counsel with specific matter
        filter_cc = build_access_filter("corporate_counsel", ["MTR-017"])
        print(f"OK: corporate_counsel with MTR-017: {filter_cc}")

        # Test paralegal with no matters
        filter_para = build_access_filter("paralegal", ["NONE"])
        print(f"OK: paralegal with NONE: {filter_para}")

        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False


def test_embeddings():
    """Test embedding model loading."""
    print("\n" + "=" * 60)
    print("TEST: Embedding Models")
    print("=" * 60)

    try:
        dense_emb = get_dense_embeddings()
        print(f"OK: Dense embeddings loaded ({dense_emb.model_name})")

        sparse_emb = get_sparse_embeddings()
        print(f"OK: Sparse embeddings loaded")

        # Test embedding a sample
        test_text = "Limitation of liability clause"
        vec = dense_emb.embed_query(test_text)
        print(f"OK: Embedded sample text, vector size: {len(vec)}")

        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False


def test_retrieval():
    """Test retrieval (requires indexed chunks)."""
    print("\n" + "=" * 60)
    print("TEST: Retrieval (requires indexed data)")
    print("=" * 60)

    try:
        result = retrieve_documents(
            query="limitation of liability",
            user_role="general_counsel",
            user_matters=["*"],
            top_k=3,
        )

        print(f"Status: {result['status']}")
        print(f"Documents found: {len(result['documents'])}")
        print(f"Sources: {len(result['sources'])}")

        if result['sources']:
            print(f"Top source: {result['sources'][0]}")

        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False


def main():
    print("=" * 60)
    print("CounselBot Component 2: Hybrid RAG Tests")
    print("=" * 60)

    results = []
    results.append(("Qdrant Init", test_qdrant_init()))
    results.append(("Collection Creation", test_collection_creation()))
    results.append(("Access Filter", test_access_filter()))
    results.append(("Embeddings", test_embeddings()))
    results.append(("Retrieval", test_retrieval()))

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")


if __name__ == "__main__":
    main()
