"""
Compare dense-only vs hybrid vs hybrid + rerank retrieval on fixed queries.

Runs as general_counsel with all matters, so access filtering doesn't affect the comparison.
For each query, prints the rank (1-5) of the first relevant chunk and the top-1 result.

Usage (from the project root, after indexing): python problem_3/compare_retrieval.py
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
for _path in (PROJECT_ROOT, PROJECT_ROOT / "problem_2", PROJECT_ROOT / "problem_3"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from langchain_qdrant import QdrantVectorStore, RetrievalMode

from problem_2.vector_store import (
    COLLECTION_NAME, DENSE_VECTOR_NAME, METADATA_KEY, build_access_filter,
    get_dense_embeddings, hybrid_retrieve, initialize_qdrant,
)
from problem_3.reranker import rerank_documents

ROLE, MATTERS = "general_counsel", ["*"]
TOP_K = 5             # results compared per method
CANDIDATES = 20       # hybrid candidate set handed to the reranker

# (query, relevant (source_document, section_title) pairs)
QUERIES = [
    ("What does Clause 12.1 say?",
     {("Vendor_MSA_Template.pdf", "12. Limitation of Liability")}),
    ("trademark TM-4851122",
     {("Trademark_and_Brand_Protection_Guide.pdf", "1. Veridian's Registered Marks")}),
    ("Section 12A mediation",
     {("Court_Filing_and_Limitation_Guide.pdf", "2. Commercial Disputes"),
      ("Court_Filing_and_Limitation_Guide.pdf", "4. Choosing the Forum")}),
    ("patent IN 512345",
     {("Patent_and_Invention_Disclosure_Process.pdf", "4. Key Patents in the Portfolio"),
      ("NovaGen_Patent_Dispute_Strategy_Note.pdf", "1. Dispute Overview"),
      ("NovaGen_Patent_Dispute_Strategy_Note.pdf", "2. Claim Chart (Claim 1 of IN 512345)")}),
    ("hotline complaint HL-2026-0447",
     {("Project_Harbor_Investigation_Interim_Report.pdf", "1. Background")}),
    ("How quickly must a vendor tell us about a data leak?",
     {("Vendor_MSA_Template.pdf", "8. Data Protection")}),
    ("Who has to sign off before we agree to pay to settle a big lawsuit?",
     {("Settlement_Authority_Matrix.pdf", None)}),
]


def is_relevant(doc, relevant) -> bool:
    src, sec = doc.metadata.get("source_document"), doc.metadata.get("section_title")
    return any(src == r_src and (r_sec is None or sec == r_sec) for r_src, r_sec in relevant)


def first_hit(docs, relevant) -> str:
    for rank, doc in enumerate(docs, start=1):
        if is_relevant(doc, relevant):
            return str(rank)
    return "miss"


def top1(docs) -> str:
    if not docs:
        return "-"
    return f"{Path(docs[0].metadata['source_document']).stem} › {docs[0].metadata['section_title']}"


def main():
    dense_store = QdrantVectorStore(
        client=initialize_qdrant(), 
        collection_name=COLLECTION_NAME,
        embedding=get_dense_embeddings(), 
        retrieval_mode=RetrievalMode.DENSE,
        vector_name=DENSE_VECTOR_NAME, 
        metadata_payload_key=METADATA_KEY,
    )
    access_filter = build_access_filter(ROLE, MATTERS)

    rows = []
    for query, relevant in QUERIES:
        dense = dense_store.similarity_search(query, k=TOP_K, filter=access_filter)
        hybrid = hybrid_retrieve(query, ROLE, MATTERS, top_k=CANDIDATES)
        reranked = rerank_documents(query, list(hybrid), top_k=TOP_K)
        rows.append((query, *(f"{first_hit(d, relevant)} ({top1(d)})" for d in (dense, hybrid[:TOP_K], reranked))))

    print("\n| Query | Dense-only | Hybrid | Hybrid + rerank |")
    print("|---|---|---|---|")
    for row in rows:
        print("| " + " | ".join(row) + " |")
    print("\nCell = rank of the first relevant chunk in the top 5 (miss = not in top 5), then the top-1 result.")


if __name__ == "__main__":
    main()
