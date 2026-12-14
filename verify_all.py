"""
CounselBot Verification & Validation Script

Tests all components end-to-end.
"""

import sys
import os
from pathlib import Path

# Add all problem folders to path
base_dir = Path(__file__).parent
sys.path.insert(0, str(base_dir / "problem_1"))
sys.path.insert(0, str(base_dir / "problem_2"))
sys.path.insert(0, str(base_dir / "problem_3"))
sys.path.insert(0, str(base_dir / "problem_4"))
sys.path.insert(0, str(base_dir / "problem_5"))


def test_component_1():
    """Test Component 1: Ingestion"""
    print("\n" + "=" * 60)
    print("TESTING COMPONENT 1: INGESTION")
    print("=" * 60)

    try:
        from ingestion import build_knowledge_base

        dataset_root = str(base_dir)
        chunks = build_knowledge_base(dataset_root)

        print(f"✓ Generated {len(chunks)} chunks")

        # Validate chunk structure
        if chunks:
            sample = chunks[0]
            required_fields = ["headings", "content", "chunk_text", "metadata"]
            metadata_fields = ["source_document", "collection", "access_roles", "matter_id", "section_title", "chunk_type"]

            for field in required_fields:
                assert field in sample, f"Missing field: {field}"

            for field in metadata_fields:
                assert field in sample["metadata"], f"Missing metadata: {field}"

            print("✓ Chunk structure valid")
            print(f"  Sample source: {sample['metadata']['source_document']}")
            print(f"  Sample collection: {sample['metadata']['collection']}")
            print(f"  Sample matter_id: {sample['metadata']['matter_id']}")

        return chunks

    except Exception as e:
        print(f"✗ Component 1 failed: {e}")
        return None


def test_component_2(chunks):
    """Test Component 2: Hybrid RAG"""
    print("\n" + "=" * 60)
    print("TESTING COMPONENT 2: HYBRID RAG")
    print("=" * 60)

    if not chunks:
        print("✗ Skipping - no chunks from Component 1")
        return False

    try:
        from retrieval import build_knowledge_base_and_index, retrieve_documents

        # Index chunks
        print("Indexing chunks into Qdrant...")
        vectorstore = build_knowledge_base_and_index(chunks[:5])  # Test with 5 chunks
        print("✓ Indexing successful")

        # Test retrieval
        print("\nTesting retrieval...")
        result = retrieve_documents(
            query="What is the limitation of liability?",
            user_role="general_counsel",
            user_matters=["*"],
            top_k=3
        )

        print(f"✓ Retrieval status: {result['status']}")
        print(f"  Documents found: {len(result['documents'])}")
        print(f"  Sources: {len(result['sources'])}")

        if result["sources"]:
            print(f"  Top source: {result['sources'][0]['source_document']}")

        return True

    except Exception as e:
        print(f"✗ Component 2 failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_component_3():
    """Test Component 3: Reranking"""
    print("\n" + "=" * 60)
    print("TESTING COMPONENT 3: RERANKING")
    print("=" * 60)

    try:
        from reranker import Reranker
        from langchain_core.documents import Document

        # Create test documents
        test_docs = [
            Document(page_content="The limitation of liability is 12 months of fees.", metadata={"source": "test1"}),
            Document(page_content="Data protection compliance requires encryption.", metadata={"source": "test2"}),
            Document(page_content="Contract renewal terms are 30 days notice.", metadata={"source": "test3"}),
        ]

        reranker = Reranker()
        reranked = reranker.rerank(
            query="What is the limitation of liability?",
            documents=test_docs,
            top_k=2
        )

        print(f"✓ Reranking successful")
        print(f"  Input: {len(test_docs)} docs → Output: {len(reranked)} docs")

        return True

    except Exception as e:
        print(f"✗ Component 3 failed: {e}")
        return False


def test_component_4():
    """Test Component 4: SQL RAG"""
    print("\n" + "=" * 60)
    print("TESTING COMPONENT 4: SQL RAG")
    print("=" * 60)

    try:
        from sql_rag import create_scoped_views, sql_rag_chain

        db_path = str(base_dir / "veridian_legal_dataset" / "veridian_legal.db")

        # Test scoped views
        print("Creating scoped views...")
        create_scoped_views(db_path, ["*"])
        print("✓ Scoped views created")

        # Test SQL chain (without LLM - just test view creation)
        print("\nTesting SQL chain structure...")
        answer = sql_rag_chain(
            question="How many contracts are under review?",
            allowed_matters=["*"],
            user_role="general_counsel"
        )

        print(f"✓ SQL chain answer: {answer}")

        return True

    except Exception as e:
        print(f"✗ Component 4 failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_component_5():
    """Test Component 5: FastAPI"""
    print("\n" + "=" * 60)
    print("TESTING COMPONENT 5: FASTAPI")
    print("=" * 60)

    try:
        from main import app, create_access_token, decode_token

        # Test token creation and decoding
        print("Testing JWT token...")
        token_data = {
            "sub": "gc.sharma",
            "role": "general_counsel",
            "matters": ["*"]
        }
        token = create_access_token(token_data)
        decoded = decode_token(token)

        print(f"✓ Token created and decoded")
        print(f"  Username: {decoded.username}")
        print(f"  Role: {decoded.role}")
        print(f"  Matters: {decoded.matters}")

        # Test app initialization
        print(f"✓ FastAPI app initialized: {app.title}")

        return True

    except Exception as e:
        print(f"✗ Component 5 failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("=" * 60)
    print("COUNSEL-BOT VERIFICATION & VALIDATION")
    print("=" * 60)

    # Test each component
    chunks = test_component_1()
    test_component_2(chunks)
    test_component_3()
    test_component_4()
    test_component_5()

    print("\n" + "=" * 60)
    print("VERIFICATION COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()
