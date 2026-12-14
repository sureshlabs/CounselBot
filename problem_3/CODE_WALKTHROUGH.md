# Component 3: Reranking — Code Reading & Verification Order

## Pipeline mental model

```
hybrid_retrieve() → ~10 candidate docs
    → Reranker.rerank() → cross-encoder scores (query, doc) pairs
    → top 5 most relevant docs → LLM context
```

Reranking is a **second-stage precision filter**: hybrid retrieval casts
wide (recall), the cross-encoder re-scores each candidate *jointly* with
the query (precision), unlike embeddings which score independently.

---

## 1. `reranker.py` — the only file

- `RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"`
  - Cross-encoder reads query+document TOGETHER → relevance score
  - Different from bi-encoder embeddings used at index time
- `TOP_K_RERANK = 5` — final context size sent to LLM

### `Reranker` class

- `__init__(model_name)` — loads CrossEncoder (downloads on first run)
- `rerank(query, documents, top_k)`:
  1. Builds `(query, doc.page_content)` pairs
  2. `model.predict(pairs)` → relevance scores
  3. Sorts descending, returns top_k `Document`s
  4. Prints score log (useful for README evidence — shows reranking
     can reorder hybrid results)

### `rerank_documents(query, documents, top_k)`

Convenience wrapper — instantiates `Reranker` and calls `.rerank()`.

## How it fits the pipeline

```
problem_2.retrieve_documents() → documents (up to 10)
        ↓
problem_3.rerank_documents()   → top 5 by cross-encoder score
        ↓
problem_5 /chat endpoint       → LLM generates answer from these only
```

## Verification checklist

- [ ] Cross-encoder model downloads once, then loads fast
- [ ] Scores are comparable across candidates (same query)
- [ ] Top-1 after rerank may differ from top-1 after hybrid —
      log this for README comparison table
- [ ] Empty input → returns `[]` (no crash)
- [ ] Only permitted docs reach reranker — reranking happens AFTER
      access filter, never before
