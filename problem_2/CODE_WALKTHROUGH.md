# Component 2: Hybrid RAG — Code Reading & Verification Order

## Pipeline mental model

```
chunks[] (from problem_1)
    → index_chunks() → Qdrant (dense + BM25 vectors + metadata)
    → hybrid_retrieve() → access filter at query level → top-k docs
    → retrieve_documents() → docs + sources + status
```

---

## 1. `vector_store.py` — storage & query layer

Read first — it owns all Qdrant interaction.

- `initialize_qdrant()` — local Qdrant client at `./qdrant_storage`
- `create_collection()` — creates collection with:
  - `dense` vector (384-dim, cosine) — semantic search
  - `bm25` sparse vector — keyword/exact-match search
- `get_dense_embeddings()` / `get_sparse_embeddings()` — model handles
  - Dense: `sentence-transformers/all-MiniLM-L6-v2`
  - Sparse: `Qdrant/bm25` (FastEmbed)
- **`build_access_filter(role, matters)`** — the security core:
  1. `collection` must be in role's allowed collections
  2. `access_roles` must contain user's role
  3. `matter_id == "NONE"` OR in user's matters (`["*"]` = bypass)
  - Returns a Qdrant `must` filter applied AT QUERY LEVEL — restricted
    chunks never leave the vector store
- `index_chunks(chunks)` — converts chunk dicts → LangChain `Document`s,
  stores via `QdrantVectorStore.from_documents(retrieval_mode=HYBRID)`
- `hybrid_retrieve(query, role, matters, top_k)` — builds filter,
  queries with `RetrievalMode.HYBRID`, returns `Document` list

## 2. `retrieval.py` — application-facing interface

- `retrieve_documents(query, user_role, user_matters, top_k)`
  - Calls `hybrid_retrieve()`
  - Returns `{documents, sources, status}` where status is one of:
    - `"ok"` — results found
    - `"no_accessible_results"` — neutral message (does NOT reveal
      that restricted matters exist)
    - `"error"` — exception
  - `sources` extracted from doc metadata for citation display
- `build_knowledge_base_and_index(chunks)` — glue: takes problem_1
  output and pushes it into Qdrant

## 3. How access control flows

```
JWT token → role + matters
     ↓
build_access_filter()          ← problem_2/vector_store.py
     ↓
Qdrant query with filter       ← restricted chunks excluded HERE,
     ↓                           not after retrieval
reranked docs → LLM             ← only permitted content reaches model
```

## Verification checklist

- [ ] `build_access_filter("paralegal", ["NONE"])` excludes `litigation`/`contracts` collections
- [ ] Same-role users with different matters get different results
- [ ] `matters=["*"]` bypasses matter filter (general_counsel)
- [ ] Empty results → `status="no_accessible_results"` with neutral message
- [ ] Both dense and sparse branches carry the filter (Qdrant HYBRID mode)
