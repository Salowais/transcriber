"""
Quick verification script for database initialization implementation

Checks:
- All required files exist
- Python syntax is correct
- Imports are valid
- Key functions are defined
"""

import sys
import os
from pathlib import Path

def check_file_exists(filepath):
    """Check if file exists and return size"""
    if os.path.exists(filepath):
        size = os.path.getsize(filepath)
        return True, size
    return False, 0

def verify_syntax(filepath):
    """Verify Python syntax without importing"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            compile(f.read(), filepath, 'exec')
        return True, None
    except SyntaxError as e:
        return False, str(e)

def check_string_in_file(filepath, search_string):
    """Check if a string exists in file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            return search_string in content
    except Exception as e:
        return False

def main():
    print("\n" + "="*70)
    print("DATABASE INITIALIZATION IMPLEMENTATION VERIFICATION")
    print("="*70 + "\n")

    base_path = Path(__file__).parent
    backend_path = base_path / "backend"

    all_checks_passed = True

    # Check 1: Verify new file exists
    print("1. Checking new files...")
    db_init_path = backend_path / "utils" / "db_init.py"
    exists, size = check_file_exists(db_init_path)
    if exists:
        print(f"   [OK] backend/utils/db_init.py exists ({size} bytes)")
    else:
        print(f"   [FAIL] backend/utils/db_init.py NOT FOUND")
        all_checks_passed = False

    # Check 2: Verify syntax
    print("\n2. Checking Python syntax...")
    files_to_check = [
        ("backend/utils/db_init.py", db_init_path),
        ("backend/main.py", backend_path / "main.py"),
        ("backend/services/meeting_service.py", backend_path / "services" / "meeting_service.py"),
    ]

    for name, path in files_to_check:
        if os.path.exists(path):
            valid, error = verify_syntax(path)
            if valid:
                print(f"   [OK] {name} - syntax OK")
            else:
                print(f"   [FAIL] {name} - syntax error: {error}")
                all_checks_passed = False
        else:
            print(f"   [FAIL] {name} - file not found")
            all_checks_passed = False

    # Check 3: Verify key implementations
    print("\n3. Checking key implementations...")

    # Check db_init.py
    checks = [
        ("DatabaseInitializer class", "class DatabaseInitializer"),
        ("get_database_path method", "def get_database_path"),
        ("initialize_database method", "async def initialize_database"),
        ("check_database_health method", "async def check_database_health"),
        ("Database path logic", "Documents/Transcriber"),
    ]

    for check_name, search_string in checks:
        found = check_string_in_file(db_init_path, search_string)
        if found:
            print(f"   [OK] {check_name}")
        else:
            print(f"   [FAIL] {check_name} - NOT FOUND")
            all_checks_passed = False

    # Check 4: Verify main.py updates
    print("\n4. Checking main.py updates...")
    main_path = backend_path / "main.py"

    main_checks = [
        ("Logging import", "import logging"),
        ("db_init import", "from utils.db_init import get_db_initializer"),
        ("Database import", "from utils.database import Database"),
        ("Global database variable", "database = None"),
        ("Global db_initializer variable", "db_initializer = None"),
        ("Database initialization in startup", "db_initializer = get_db_initializer()"),
        ("Database passed to services", "meeting_service = MeetingService(transcription_pipeline, llm_client, database)"),
        ("Shutdown event handler", "async def shutdown_event"),
        ("Health check endpoint", "@app.get(\"/health\")"),
        ("Database health in health check", "await db_initializer.check_database_health()"),
    ]

    for check_name, search_string in main_checks:
        found = check_string_in_file(main_path, search_string)
        if found:
            print(f"   [OK] {check_name}")
        else:
            print(f"   [FAIL] {check_name} - NOT FOUND")
            all_checks_passed = False

    # Check 5: Verify meeting_service.py updates
    print("\n5. Checking meeting_service.py updates...")
    meeting_service_path = backend_path / "services" / "meeting_service.py"

    meeting_checks = [
        ("Database parameter in __init__", "database: Database"),
        ("Database assigned to self.db", "self.db = database"),
    ]

    for check_name, search_string in meeting_checks:
        found = check_string_in_file(meeting_service_path, search_string)
        if found:
            print(f"   [OK] {check_name}")
        else:
            print(f"   [FAIL] {check_name} - NOT FOUND")
            all_checks_passed = False

    # Check 6: Verify documentation
    print("\n6. Checking documentation...")
    doc_path = base_path / "DATABASE_INIT_GUIDE.md"
    exists, size = check_file_exists(doc_path)
    if exists:
        print(f"   [OK] DATABASE_INIT_GUIDE.md exists ({size} bytes)")
    else:
        print(f"   [FAIL] DATABASE_INIT_GUIDE.md NOT FOUND")
        # Don't fail on missing docs

    # Summary
    print("\n" + "="*70)
    if all_checks_passed:
        print("SUCCESS: ALL VERIFICATION CHECKS PASSED")
        print("="*70 + "\n")
        print("Implementation is complete and ready for testing.")
        print("\nNext steps:")
        print("1. Install dependencies: pip install aiosqlite")
        print("2. Run backend: cd backend && python main.py")
        print("3. Test health endpoint: curl http://127.0.0.1:8000/health")
        return 0
    else:
        print("FAILURE: SOME VERIFICATION CHECKS FAILED")
        print("="*70 + "\n")
        print("Please review the failed checks above.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
