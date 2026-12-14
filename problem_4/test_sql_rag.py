"""
Test script for CounselBot Component 4: SQL RAG
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from problem_4.sql_rag import (
    create_scoped_views,
    get_scoped_db,
    run_sql_rag,
    sql_rag_chain,
    DB_PATH,
)


def test_scoped_views():
    """Test scoped view creation."""
    print("=" * 60)
    print("TEST: Scoped Views Creation")
    print("=" * 60)

    db_path = DB_PATH

    try:
        # Test with all matters
        create_scoped_views(db_path, ["*"], "test_user_all")
        print("OK: Scoped views created for matters=['*']")

        # Test with specific matters
        create_scoped_views(db_path, ["MTR-017"], "test_user_017")
        print("OK: Scoped views created for matters=['MTR-017']")

        # Test with no matters
        create_scoped_views(db_path, ["NONE"], "test_user_none")
        print("OK: Scoped views created for matters=['NONE']")

        return True
    except Exception as e:
        print(f"FAIL: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_scoped_db():
    """Test scoped database connection."""
    print("\n" + "=" * 60)
    print("TEST: Scoped Database Connection")
    print("=" * 60)

    db_path = DB_PATH

    try:
        db = get_scoped_db(db_path, ["*"], "test_user", ["scoped_contracts_register", "scoped_litigation_cases"])
        print(f"OK: Scoped database connected")
        print(f"Tables: {db.get_usable_table_names()}")

        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False


def test_sql_rag():
    """Test SQL RAG chain (requires Groq API key)."""
    print("\n" + "=" * 60)
    print("TEST: SQL RAG Chain")
    print("=" * 60)

    try:
        # sql_rag_chain(question, allowed_matters, user_role) -> str
        answer = sql_rag_chain("How many contracts are under review?", ["*"], "general_counsel")
        print(f"sql_rag_chain answer: {answer}")
        if not isinstance(answer, str):
            print("FAIL: sql_rag_chain must return a string")
            return False

        result = run_sql_rag(
            question="How many contracts are under review?",
            allowed_matters=["*"],
            user_role="general_counsel",
            user_id="test_gc",
        )

        print(f"Status: {result['status']}")
        print(f"Answer: {result['answer']}")
        print(f"SQL: {result.get('sql', 'N/A')}")

        return result['status'] == 'ok'
    except Exception as e:
        print(f"FAIL: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_role_restriction():
    """Test role-based table access restriction."""
    print("\n" + "=" * 60)
    print("TEST: Role-Based Restriction")
    print("=" * 60)

    try:
        # Paralegal should be denied SQL access
        result = run_sql_rag(
            question="How many contracts?",
            allowed_matters=["NONE"],
            user_role="paralegal",
            user_id="test_para",
        )

        print(f"Status: {result['status']}")
        print(f"Answer: {result['answer']}")

        if result['status'] == 'role_restricted':
            print("OK: Paralegal correctly restricted")
            return True
        else:
            print("FAIL: Paralegal should be restricted")
            return False

    except Exception as e:
        print(f"FAIL: {e}")
        return False


def main():
    print("=" * 60)
    print("CounselBot Component 4: SQL RAG Tests")
    print("=" * 60)

    results = []
    results.append(("Scoped Views", test_scoped_views()))
    results.append(("Scoped DB", test_scoped_db()))
    results.append(("SQL RAG Chain", test_sql_rag()))
    results.append(("Role Restriction", test_role_restriction()))

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")


if __name__ == "__main__":
    main()
