"""
CounselBot Component 4: SQL RAG

Natural language to SQL with matter-scoped views.
"""

# type: ignore
# pyright: reportMissingImports=false

import sqlite3
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.utilities import SQLDatabase
from langchain_groq import ChatGroq
from sqlalchemy import create_engine

# Load the project-root .env for local development.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

# Configuration
DB_PATH = str(Path(__file__).resolve().parents[1] / "veridian_legal_dataset" / "veridian_legal.db")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "your-api-key-here")

_MATTER_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def _safe_user_id(user_id: str) -> str:
    """Make a user id safe for use inside a SQL identifier (e.g. 'adv.rao' -> 'adv_rao')."""
    return re.sub(r"[^A-Za-z0-9_]", "_", user_id)


def _view_names(user_id: str) -> tuple[str, str]:
    safe_id = _safe_user_id(user_id)
    return f"scoped_contracts_register_{safe_id}", f"scoped_litigation_cases_{safe_id}"


def create_scoped_views(db_path: str, allowed_matters: list[str], user_id: str = "default"):
    """
    Create user-specific matter-scoped views in the database.

    Each user gets their own scoped views to avoid race conditions and data leaks.
    View names include user_id to isolate per-user state.

    Args:
        db_path: Path to SQLite database
        allowed_matters: List of matter IDs user can access, or ["*"] for all
        user_id: Unique user identifier (e.g., username) for view naming
    """
    contracts_view, litigation_view = _view_names(user_id)

    if "*" in allowed_matters:
        where_clause = ""
    else:
        matters = [m for m in allowed_matters if m != "NONE"]
        if any(not _MATTER_ID_RE.match(m) for m in matters):
            raise ValueError(f"Invalid matter id in {allowed_matters}")
        matters_sql = ", ".join(f"'{m}'" for m in matters)
        where_clause = "WHERE matter_id = 'NONE'"
        if matters_sql:
            where_clause += f" OR matter_id IN ({matters_sql})"

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        # SQLite has no CREATE OR REPLACE VIEW, so drop and recreate.
        for view, table in ((contracts_view, "contracts_register"), (litigation_view, "litigation_cases")):
            cursor.execute(f'DROP VIEW IF EXISTS "{view}"')
            cursor.execute(f'CREATE VIEW "{view}" AS SELECT * FROM {table} {where_clause}')
        conn.commit()
    finally:
        conn.close()
    print(f"Created scoped views for user {user_id} with matters: {allowed_matters}")


def get_scoped_db(db_path: str, allowed_matters: list[str], user_id: str, allowed_views: list[str]) -> SQLDatabase:
    """
    Get SQLDatabase instance with user-specific scoped views.

    Args:
        db_path: Path to SQLite database
        allowed_matters: List of matter IDs user can access
        user_id: Unique user identifier for view naming
        allowed_views: List of view base names this role can access

    Returns:
        SQLDatabase instance pointing to user's scoped views
    """
    create_scoped_views(db_path, allowed_matters, user_id)

    # Expose ONLY the user's scoped views (not raw tables) so the LLM never sees
    # contracts_register or litigation_cases directly. Views need view_support=True.
    safe_id = _safe_user_id(user_id)
    user_view_names = [f"{view}_{safe_id}" for view in allowed_views]
    engine = create_engine(f"sqlite:///{db_path}")
    # SQLite has no materialized views; some langchain-community versions call
    # get_materialized_view_names() when view_support=True, which SQLite doesn't implement.
    engine.dialect.get_materialized_view_names = lambda *args, **kwargs: []
    return SQLDatabase(engine, include_tables=user_view_names, view_support=True)


def _categorical_values(db_path: str, view_names: list[str], max_distinct: int = 15) -> str:
    """List the exact values of low-cardinality text columns so the LLM matches casing/spelling."""
    lines = []
    conn = sqlite3.connect(db_path)
    try:
        for view in view_names:
            for _, col, col_type, *_ in conn.execute(f'PRAGMA table_info("{view}")'):
                if col_type.upper() != "TEXT" or col.endswith(("_id", "_date")):
                    continue
                values = [r[0] for r in conn.execute(
                    f'SELECT DISTINCT "{col}" FROM "{view}" LIMIT {max_distinct + 1}')]
                if 0 < len(values) <= max_distinct:
                    lines.append(f"{view}.{col}: {', '.join(repr(v) for v in values)}")
    finally:
        conn.close()
    return "\n".join(lines)


def _is_read_only_sql(sql: str, allowed_tables: list[str] | None = None) -> bool:
    """
    Check if SQL is a single SELECT statement (read-only).

    Args:
        sql: SQL query string

    Returns:
        True if read-only SELECT, False otherwise
    """
    sql_clean = sql.strip().upper()

    # Must start with SELECT
    if not sql_clean.startswith("SELECT"):
        return False

    # Must not contain write operations
    forbidden = ["INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "TRUNCATE", "REPLACE",
                 "ATTACH", "DETACH", "PRAGMA", "VACUUM"]
    for keyword in forbidden:
        if re.search(rf"\b{keyword}\b", sql_clean):
            return False

    # Must not contain multiple statements (semicolons)
    if ";" in sql_clean[:-1]:  # Allow trailing semicolon
        return False

    if allowed_tables is not None:
        referenced_tables = re.findall(
            r"\b(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_]*)",
            sql,
            flags=re.IGNORECASE,
        )
        if any(table not in allowed_tables for table in referenced_tables):
            return False

    return True


def clean_sql(llm_output: str) -> str:
    """
    Clean LLM output to extract only the SQL statement.

    Removes markdown code fences, explanation text, and extracts the SELECT statement.

    Args:
        llm_output: Raw output from LLM

    Returns:
        Cleaned SQL statement
    """
    # Remove markdown code fences
    sql = re.sub(r'```sql|```', '', llm_output, flags=re.IGNORECASE)

    # Extract only the SELECT statement (handles SELECT ... FROM ... ; pattern)
    match = re.search(r'SELECT.*?(?=;|$)', sql, re.DOTALL | re.IGNORECASE)
    if match:
        sql = match.group(0).strip()
    return sql

def sql_rag_chain(
    question: str,
    allowed_matters: list[str],
    user_role: str,
    user_id: str = "default",
) -> str:
    """
    SQL RAG: question + allowed_matters + user_role in, natural-language answer out.

    user_role is required because it decides which scoped views the SQL may read
    (general_counsel: contracts + litigation, corporate_counsel: contracts only).
    """
    return run_sql_rag(question, allowed_matters, user_role, user_id)["answer"]


def run_sql_rag(question: str, allowed_matters: list[str], user_role: str, user_id: str = "default") -> dict:
    """
    Execute SQL RAG chain for analytical questions, returning the answer with its SQL and status.

    Args:
        question: User's natural language question
        allowed_matters: List of matter IDs user can access
        user_role: User's role (determines which views they can access)
        user_id: Unique user identifier for view naming

    Returns:
        Dict with 'answer', 'sql', 'status'
    """
    # Role-based view access (per PDF: SQL RAG only for general_counsel and corporate_counsel)
    role_views = {
        "general_counsel": ["scoped_contracts_register", "scoped_litigation_cases"],
        "corporate_counsel": ["scoped_contracts_register"],  # contracts only
        "litigation_counsel": [],  # No SQL access (per PDF)
        "compliance_officer": [],  # No SQL access
        "paralegal": [],  # No SQL access
    }

    allowed_views = role_views.get(user_role, [])

    if not allowed_views:
        return {
            "answer": "You do not have permission to access analytical data.",
            "sql": None,
            "status": "role_restricted"
        }

    litigation_terms = ("litigation", "lawsuit", "case", "hearing", "claim", "dispute", "arbitration",
                        "defendant", "plaintiff", "exposure", "outside counsel")
    if "scoped_litigation_cases" not in allowed_views and any(t in question.lower() for t in litigation_terms):
        return {
            "answer": f"As a {user_role.replace('_', ' ')}, you can only run analytical queries on the contracts register.",
            "sql": None,
            "status": "role_restricted"
        }

    try:
        # Get scoped database with user-specific views and schema isolation
        db = get_scoped_db(DB_PATH, allowed_matters, user_id, allowed_views)

        # Initialize LLM
        llm = ChatGroq(
            model=os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b"),
            api_key=GROQ_API_KEY,
        )

        # Generate SQL with only the allowed, matter-scoped schema visible.
        generation_prompt = (
            "You are a SQLite SQL generator. Return exactly one SQL SELECT statement and no explanation.\n"
            "Use only the following database schema:\n"
            f"{db.get_table_info()}\n\n"
            "Exact values of categorical columns (use these exact strings when filtering):\n"
            f"{_categorical_values(DB_PATH, [f'{view}_{_safe_user_id(user_id)}' for view in allowed_views])}\n\n"
            f"Question: {question}"
        )
        generation_response = llm.invoke(generation_prompt)
        raw_sql = generation_response.content if hasattr(generation_response, "content") else str(generation_response)

        # Clean before any database execution.
        sql = clean_sql(raw_sql)

        allowed_table_names = [f"{view}_{_safe_user_id(user_id)}" for view in allowed_views]
        if not sql or not _is_read_only_sql(sql, allowed_table_names):
            return {
                "answer": "Query rejected: only SELECT statements are allowed.",
                "sql": sql,
                "status": "error"
            }

        # Execute the cleaned SQL, then pass the result to the LLM.
        query_result = db.run(sql)

        answer_prompt = (
            "Answer the natural-language question using only the SQL query result below.\n"
            "Do not claim that any data exists beyond the result.\n\n"
            f"Question: {question}\n"
            f"SQL: {sql}\n"
            f"SQL result: {query_result}"
        )
        answer_response = llm.invoke(answer_prompt)
        answer = answer_response.content if hasattr(answer_response, "content") else str(answer_response)

        return {
            "answer": answer,
            "sql": sql,
            "status": "ok"
        }

    except Exception as e:
        return {
            "answer": f"Error executing SQL query: {str(e)}",
            "sql": None,
            "status": "error"
        }
