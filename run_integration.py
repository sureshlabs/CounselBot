"""
CounselBot Integration Script

Connects all components:
1. Component 1: Ingestion → chunks
2. Component 2: Hybrid RAG → index chunks into Qdrant
3. Component 5: FastAPI → start server

Run this to set up the complete system.
"""

import sys
import os
from pathlib import Path

# Add problem folders to path
sys.path.insert(0, str(Path(__file__).parent / "problem_1"))
sys.path.insert(0, str(Path(__file__).parent / "problem_2"))
sys.path.insert(0, str(Path(__file__).parent / "problem_3"))
sys.path.insert(0, str(Path(__file__).parent / "problem_4"))
sys.path.insert(0, str(Path(__file__).parent / "problem_5"))

from ingestion import build_knowledge_base
from retrieval import build_knowledge_base_and_index


def main():
    print("=" * 60)
    print("CounselBot Integration Setup")
    print("=" * 60)

    # Configuration
    dataset_root = str(Path(__file__).resolve().parent)

    # Step 1: Build knowledge base (Component 1)
    print("\n[STEP 1] Building knowledge base...")
    chunks = build_knowledge_base(dataset_root)
    print(f"Generated {len(chunks)} chunks")

    # Step 2: Index into Qdrant (Component 2)
    print("\n[STEP 2] Indexing into Qdrant...")
    try:
        vectorstore = build_knowledge_base_and_index(chunks)
        print("Indexing complete!")
    except Exception as e:
        print(f"Indexing failed: {e}")
        print("Make sure Qdrant dependencies are installed: pip install -r requirements.txt")
        return

    if "--no-serve" in sys.argv:
        return

    # Local Qdrant allows one client per folder: release it before the API opens its own.
    from vector_store import initialize_qdrant
    initialize_qdrant().close()
    initialize_qdrant.cache_clear()

    # Step 3: Start FastAPI server (Component 5)
    print("\n[STEP 3] Starting FastAPI server...")
    print("Server will run on http://localhost:8000")
    print("Press Ctrl+C to stop")
    print("=" * 60)

    # Import and run the FastAPI app
    from problem_5.main import app
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
