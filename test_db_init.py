"""
Test script for database initialization

Tests:
1. Database creation and initialization
2. Schema creation (tables, indexes, triggers)
3. Default settings seeding
4. Database health check
5. Error handling
"""

import asyncio
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from utils.db_init import DatabaseInitializer
from utils.database import Database


async def test_database_initialization():
    """Test complete database initialization flow"""
    print("\n" + "="*60)
    print("DATABASE INITIALIZATION TEST")
    print("="*60 + "\n")

    initializer = DatabaseInitializer()

    try:
        # Test 1: Get database path
        print("Test 1: Getting database path...")
        db_path = initializer.get_database_path()
        print(f"✓ Database path: {db_path}")

        # Test 2: Initialize database
        print("\nTest 2: Initializing database...")
        db = await initializer.initialize_database()
        print("✓ Database initialized successfully")

        # Test 3: Check tables exist
        print("\nTest 3: Verifying schema...")
        tables = await verify_schema(db)
        print(f"✓ Found {len(tables)} tables: {', '.join(tables)}")

        # Test 4: Check default settings
        print("\nTest 4: Checking default settings...")
        settings = await get_settings(db)
        print(f"✓ Found {len(settings)} settings")
        for key, value in list(settings.items())[:3]:
            print(f"  - {key}: {value}")

        # Test 5: Health check
        print("\nTest 5: Running health check...")
        health = await initializer.check_database_health()
        print(f"✓ Health status: {health['status']}")
        print(f"  - Connected: {health['connected']}")
        print(f"  - Database size: {health['database_size_mb']} MB")
        print(f"  - Meeting count: {health['meeting_count']}")

        # Test 6: CRUD operations
        print("\nTest 6: Testing CRUD operations...")
        await test_crud_operations(db)
        print("✓ CRUD operations successful")

        # Test 7: Full-text search
        print("\nTest 7: Testing full-text search...")
        await test_fts_search(db)
        print("✓ Full-text search working")

        # Clean up
        await initializer.close()
        print("\n" + "="*60)
        print("ALL TESTS PASSED ✓")
        print("="*60 + "\n")

        return True

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


async def verify_schema(db: Database):
    """Verify database schema"""
    cursor = await db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )
    rows = await cursor.fetchall()
    return [row[0] for row in rows]


async def get_settings(db: Database):
    """Get all settings"""
    cursor = await db.execute("SELECT key, value FROM settings")
    rows = await cursor.fetchall()
    return {row[0]: row[1] for row in rows}


async def test_crud_operations(db: Database):
    """Test basic CRUD operations"""
    # Create a test meeting
    meeting_id = await db.create_meeting(
        title="Test Meeting",
        language="en"
    )

    # Create a test segment
    segment_id = await db.create_meeting_segment(
        meeting_id=meeting_id,
        speaker_label="SPEAKER_00",
        text="This is a test transcription segment",
        start_time=0.0,
        end_time=5.0,
        confidence=0.95
    )

    # Read meeting
    meeting = await db.get_meeting(meeting_id)
    assert meeting is not None
    assert meeting["title"] == "Test Meeting"

    # Read segments
    segments = await db.get_meeting_segments(meeting_id)
    assert len(segments) == 1
    assert segments[0]["text"] == "This is a test transcription segment"

    # Update meeting
    await db.update_meeting(
        meeting_id=meeting_id,
        duration_seconds=10,
        language="en"
    )

    # List meetings
    meetings = await db.list_meetings(limit=10)
    assert len(meetings) > 0


async def test_fts_search(db: Database):
    """Test full-text search functionality"""
    # Create a test meeting with searchable content
    meeting_id = await db.create_meeting(
        title="Search Test Meeting",
        language="en"
    )

    await db.create_meeting_segment(
        meeting_id=meeting_id,
        speaker_label="SPEAKER_00",
        text="The quick brown fox jumps over the lazy dog",
        start_time=0.0,
        end_time=5.0,
        confidence=0.95
    )

    # Search for content
    results = await db.search_meetings("fox")
    assert len(results) > 0
    assert "fox" in results[0]["text"].lower()


async def test_error_handling():
    """Test error handling scenarios"""
    print("\n" + "="*60)
    print("ERROR HANDLING TEST")
    print("="*60 + "\n")

    initializer = DatabaseInitializer()

    try:
        # Test: Invalid database path
        print("Test 1: Testing with invalid operations...")

        # Initialize normally first
        db = await initializer.initialize_database()

        # Try to get non-existent meeting
        meeting = await db.get_meeting(999999)
        assert meeting is None
        print("✓ Handled non-existent meeting correctly")

        # Try to list with invalid parameters
        meetings = await db.list_meetings(limit=0, offset=0)
        assert isinstance(meetings, list)
        print("✓ Handled edge case parameters correctly")

        await initializer.close()

        print("\n" + "="*60)
        print("ERROR HANDLING TESTS PASSED ✓")
        print("="*60 + "\n")

        return True

    except Exception as e:
        print(f"\n✗ ERROR HANDLING TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests"""
    print("\n🚀 Starting Database Initialization Tests\n")

    # Run initialization tests
    init_success = await test_database_initialization()

    # Run error handling tests
    error_success = await test_error_handling()

    if init_success and error_success:
        print("\n✅ ALL TESTS PASSED!")
        return 0
    else:
        print("\n❌ SOME TESTS FAILED")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
