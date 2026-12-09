"""Standalone verification script for hyphenated filename search fix.

Phase 7 UAT Finding #1 Regression: Document search crashes on hyphenated filenames.
This script verifies the fix works without requiring pytest.
"""
import tempfile
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from app.services.documents.storage import init_documents_storage, get_documents_db_connection
from app.services.documents.service import search_documents, escape_fts5_query


def test_escape_fts5_query():
    """Test the escape function handles special characters."""
    print("\n1. Testing escape_fts5_query() function...")

    # Test hyphenated query
    result = escape_fts5_query("demo-report")
    expected = '"demo-report"'
    assert result == expected, f"Expected {expected}, got {result}"
    print(f"   ✓ Hyphenated query: {result}")

    # Test query with quotes
    result = escape_fts5_query('annual "audit" report')
    expected = '"annual ""audit"" report"'
    assert result == expected, f"Expected {expected}, got {result}"
    print(f"   ✓ Query with quotes: {result}")

    # Test simple query
    result = escape_fts5_query("report")
    expected = '"report"'
    assert result == expected, f"Expected {expected}, got {result}"
    print(f"   ✓ Simple query: {result}")

    print("   ✅ All escape tests passed")


def test_search_hyphenated_filename():
    """Test searching for hyphenated filename (the actual bug fix)."""
    print("\n2. Testing search_documents() with hyphenated filename...")

    with tempfile.TemporaryDirectory() as tmpdir:
        docs_root = Path(tmpdir) / 'documents'
        db_path = docs_root / 'metadata.db'

        # Initialize storage
        init_documents_storage(docs_root, db_path)
        print("   ✓ Storage initialized")

        # Insert document with hyphenated filename
        conn = get_documents_db_connection(db_path)
        try:
            conn.execute('''
                INSERT INTO documents
                (id, filename, category, description, uploader, upload_date,
                 file_size, mime_type, storage_path, tags, deleted, deleted_at, deleted_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                'demo-doc-1',
                'demo-report-2026.pdf',
                'reports',
                'Demo report with hyphen',
                'testuser',
                datetime.now().isoformat(),
                1024,
                'application/pdf',
                '2026/12/demo-doc-1.pdf',
                None,
                0,
                None,
                None
            ))
            conn.commit()
            print("   ✓ Test document inserted: demo-report-2026.pdf")
        finally:
            conn.close()

        # Search for hyphenated filename (this previously caused HTTP 500)
        try:
            results = search_documents(db_path, 'demo-report')
            assert len(results) == 1, f"Expected 1 result, got {len(results)}"
            assert results[0]['id'] == 'demo-doc-1', f"Wrong document ID: {results[0]['id']}"
            assert results[0]['filename'] == 'demo-report-2026.pdf', f"Wrong filename: {results[0]['filename']}"
            print(f"   ✓ Search found document: {results[0]['filename']}")
            print("   ✅ Hyphenated search test passed")
            return True
        except Exception as e:
            print(f"   ❌ Search failed with error: {e}")
            return False


def test_search_one_word():
    """Test that normal one-word searches still work."""
    print("\n3. Testing search_documents() with one-word query...")

    with tempfile.TemporaryDirectory() as tmpdir:
        docs_root = Path(tmpdir) / 'documents'
        db_path = docs_root / 'metadata.db'

        # Initialize storage
        init_documents_storage(docs_root, db_path)

        # Insert document
        conn = get_documents_db_connection(db_path)
        try:
            conn.execute('''
                INSERT INTO documents
                (id, filename, category, description, uploader, upload_date,
                 file_size, mime_type, storage_path, tags, deleted, deleted_at, deleted_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                'test-doc',
                'test-report.pdf',
                'reports',
                'Test document',
                'testuser',
                datetime.now().isoformat(),
                1024,
                'application/pdf',
                '2026/12/test-doc.pdf',
                None,
                0,
                None,
                None
            ))
            conn.commit()
            print("   ✓ Test document inserted: test-report.pdf")
        finally:
            conn.close()

        # Search for one word
        try:
            results = search_documents(db_path, 'report')
            assert len(results) == 1, f"Expected 1 result, got {len(results)}"
            print(f"   ✓ Search found document: {results[0]['filename']}")
            print("   ✅ One-word search test passed")
            return True
        except Exception as e:
            print(f"   ❌ Search failed with error: {e}")
            return False


def main():
    """Run all verification tests."""
    print("=" * 60)
    print("Verification: Document Search Hyphen Fix")
    print("Phase 7 UAT Finding #1 Regression")
    print("=" * 60)

    try:
        # Test 1: Escape function
        test_escape_fts5_query()

        # Test 2: Hyphenated search (the bug we're fixing)
        success_hyphen = test_search_hyphenated_filename()

        # Test 3: One-word search (regression check)
        success_oneword = test_search_one_word()

        # Summary
        print("\n" + "=" * 60)
        if success_hyphen and success_oneword:
            print("✅ ALL TESTS PASSED - Fix is working correctly")
            print("=" * 60)
            return 0
        else:
            print("❌ SOME TESTS FAILED - Review the errors above")
            print("=" * 60)
            return 1

    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
