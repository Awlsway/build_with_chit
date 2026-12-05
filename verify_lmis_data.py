"""Quick LMIS data access verification for WP-05B.

Verifies:
1. LMIS database can be opened
2. Required tables are present
3. Can read transaction data
4. Data structure matches expectations
"""
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / 'backend'))

from app.services.data_sources.lmis_reader import LMISReader, LMIS_SHAPE_REQUIRED
from app.repositories.access_ado import ROOT

def verify_lmis_access():
    """Verify LMIS database access and structure."""

    print("=" * 60)
    print("LMIS Data Access Verification for WP-05B")
    print("=" * 60)
    print()

    # Database path
    lmis_path = ROOT / '.private/inputs/LMY6.accdb'

    print(f"Database: {lmis_path}")
    print(f"Exists: {lmis_path.exists()}")
    print()

    if not lmis_path.exists():
        print("❌ LMIS database not found!")
        return False

    try:
        # Initialize reader
        print("Initializing LMIS reader...")
        reader = LMISReader(str(lmis_path), password='')

        # Get available tables
        print("Getting available tables...")
        reader.connection_manager.open()
        try:
            available_tables = reader.connection_manager.get_table_names()
            print(f"Found {len(available_tables)} tables")
            print()

            # Validate shape
            print("Validating LMIS shape (required tables):")
            is_valid = reader.validate_shape(available_tables)

            for table in LMIS_SHAPE_REQUIRED:
                present = any(t.lower().replace(' ', '') == table.lower().replace(' ', '')
                            for t in available_tables)
                status = "✅" if present else "❌"
                print(f"  {status} {table}")

            print()
            print(f"Shape Valid: {'✅ YES' if is_valid else '❌ NO'}")
            print()

            if not is_valid:
                print("❌ LMIS database does not have required tables!")
                return False

            # Try reading a small sample from each table
            print("Reading sample data from required tables:")
            for table in LMIS_SHAPE_REQUIRED[:3]:  # First 3 tables
                try:
                    data = reader.read_tables([table])
                    rows = len(data.get(table, []))
                    print(f"  ✅ {table}: {rows} rows")
                except Exception as e:
                    print(f"  ❌ {table}: Error - {e}")
                    return False

            print()
            print("=" * 60)
            print("✅ LMIS DATA ACCESS VERIFIED")
            print("=" * 60)
            print()
            print("Summary:")
            print("  ✅ Database accessible")
            print("  ✅ All required tables present")
            print("  ✅ Can read transaction data")
            print("  ✅ Ready for WP-05B implementation")
            print()

            return True

        finally:
            try:
                reader.connection_manager.close()
            finally:
                reader.connection_manager.release()

    except Exception as e:
        print()
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = verify_lmis_access()
    sys.exit(0 if success else 1)
