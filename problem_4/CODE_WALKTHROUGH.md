# Component 4: SQL RAG — Code Reading & Verification Order

## Pipeline mental model

```
question + role + allowed_matters
    → role check (which tables?)
    → create_scoped_views() → matter-filtered SQL views
    → LLM generates SQL against scoped views ONLY
    → execute → LLM converts rows → natural-language answer
```

The security rule: **the LLM never sees raw tables.** It only sees
views that already exclude unauthorized matter rows — so even a perfect
`SELECT *` cannot leak restricted data.

---

## 1. `sql_rag.py` — the only file

### Configuration

- `DB_PATH` — `veridian_legal.db` (SQLite)

### `create_scoped_views(db_path, allowed_matters, user_id)`

- Creates user-specific views: `scoped_contracts_register_{user_id}`, `scoped_litigation_cases_{user_id}`
- `["*"]` in matters → creates unfiltered views (GC sees all)
- Otherwise → views contain only `matter_id='NONE'` + user's matters
- Uses `CREATE OR REPLACE VIEW` — updates filter on new user sessions
- View names include user_id to avoid race conditions and data leaks

### `get_scoped_db(db_path, allowed_matters, user_id, allowed_views)`

- Creates user-specific scoped views
- Sets `db._include_tables` to ONLY user's scoped views (not raw tables)
- Ensures LLM never sees contracts_register or litigation_cases directly

### `clean_sql(llm_output)`

- Strips markdown code fences (```sql, ```)
- Extracts only the SELECT statement using regex
- Removes explanation text prefix/suffix from LLM output

### `_is_read_only_sql(sql)`

- Validates SQL is a single SELECT statement
- Rejects INSERT, UPDATE, DELETE, DROP, CREATE, ALTER, TRUNCATE, REPLACE
- Rejects multiple statements (semicolons except trailing)
- Enforces read-only execution

### `sql_rag_chain(question, allowed_matters, user_role) -> str`

Returns only the natural-language answer. `user_role` is required (it picks the scoped views); `user_id` is optional.
Delegates to `run_sql_rag(question, allowed_matters, user_role, user_id) -> dict` (`answer`, `sql`, `status`), which `/chat` uses.

### `run_sql_rag(...)` — main logic

Role → table access map (per PDF: SQL RAG only for general_counsel and corporate_counsel):

| Role | Views accessible |
|------|-----------------|
| `general_counsel` | contracts + litigation |
| `corporate_counsel` | contracts only |
| `litigation_counsel` | none → `role_restricted` |
| `compliance_officer`, `paralegal` | none → `role_restricted` |

Flow: role check → create user-specific views → set schema isolation → `create_sql_agent` (Groq LLM) → invoke → clean SQL → validate read-only → returns `{answer, sql, status}`.

## Key security properties

- **Aggregate safety**: `COUNT(*)`/`SUM()` run on scoped views — counts
  can't leak hidden rows (this is the SQL equivalent of query-level
  filtering in problem_2)
- **Schema isolation**: `_include_tables` ensures LLM sees ONLY user's scoped views, never raw tables
- **User isolation**: User-specific view names prevent race conditions — each user has their own views
- **Prompt injection immune**: matters come from JWT, not the question
- **Read-only enforcement**: `_is_read_only_sql()` rejects non-SELECT queries
- **SQL cleaning**: `clean_sql()` strips markdown fences before validation

## Verification checklist

- [ ] `adv.rao` (MTR-017) vs `adv.nair` (MTR-031) get different counts
      for the same matter-scoped question — README evidence
- [ ] `para.sneha` → `role_restricted` on any analytical question
- [ ] `gc.sharma` `["*"]` sees all rows
- [ ] SQL generation handles ₹ lakh ↔ crore unit questions
- [ ] Markdown-fenced SQL output is cleaned before execution
- [ ] Non-SELECT queries are rejected by `_is_read_only_sql()`
- [ ] `litigation_counsel` → `role_restricted` (SQL RAG only for GC and CC per PDF)
- [ ] LLM schema shows ONLY scoped views, not raw tables (via `_include_tables`)
- [ ] User-specific view names prevent race conditions between concurrent users
