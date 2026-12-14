"""
Test script for CounselBot Component 1: Document Ingestion
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from ingestion import build_knowledge_base


def main():
    dataset_root = r"C:\Users\sures\Downloads\AI\Assignment\2-Assignment\CounselBot"

    print("=" * 60)
    print("CounselBot Component 1: Document Ingestion Test")
    print("=" * 60)
    print(f"Dataset: {dataset_root}\n")

    # Build knowledge base
    chunks = build_knowledge_base(dataset_root)

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total chunks: {len(chunks)}")

    if chunks:
        # Show sample chunk
        sample = chunks[0]
        print("\nSample chunk:")
        print(f"  source_document: {sample['metadata']['source_document']}")
        print(f"  collection: {sample['metadata']['collection']}")
        print(f"  access_roles: {sample['metadata']['access_roles']}")
        print(f"  matter_id: {sample['metadata']['matter_id']}")
        print(f"  section_title: {sample['metadata']['section_title']}")
        print(f"  chunk_type: {sample['metadata']['chunk_type']}")
        print(f"  headings: {sample['headings']}")
        print(f"  content (first 200 chars): {sample['content'][:200]}...")
        print(f"  chunk_text (first 200 chars): {sample['chunk_text'][:200]}...")

        # Count by collection
        collections = {}
        for c in chunks:
            coll = c["metadata"]["collection"]
            collections[coll] = collections.get(coll, 0) + 1

        print("\nChunks by collection:")
        for coll, count in sorted(collections.items()):
            print(f"  {coll}: {count}")

        # Count by chunk_type
        types = {}
        for c in chunks:
            ct = c["metadata"]["chunk_type"]
            types[ct] = types.get(ct, 0) + 1

        print("\nChunks by type:")
        for ct, count in sorted(types.items()):
            print(f"  {ct}: {count}")


if __name__ == "__main__":
    main()
