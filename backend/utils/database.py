"""
Database Layer - SQLite with FTS5

Manages meeting storage and search.
"""

import aiosqlite
from typing import Optional, List, Dict, Any
from datetime import datetime
import os


class Database:
    """SQLite database manager"""

    def __init__(self, db_path: str = "transcriber.db"):
        """
        Initialize database

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.db = None

    async def initialize(self):
        """Create database tables if they don't exist"""
        self.db = await aiosqlite.connect(self.db_path)

        # Enable WAL mode for better concurrency
        await self.db.execute("PRAGMA journal_mode=WAL")

        # Create meetings table
        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS meetings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title VARCHAR(255) NOT NULL,
                duration_seconds INTEGER DEFAULT 0,
                language VARCHAR(10),
                recording_type VARCHAR(20) DEFAULT 'microphone',
                audio_path VARCHAR(500),
                source_application VARCHAR(100),
                audio_device VARCHAR(200),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create meeting segments table
        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS meeting_segments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                meeting_id INTEGER NOT NULL,
                speaker_label VARCHAR(50) NOT NULL,
                text TEXT NOT NULL,
                start_time REAL NOT NULL,
                end_time REAL NOT NULL,
                confidence REAL,
                FOREIGN KEY (meeting_id) REFERENCES meetings(id) ON DELETE CASCADE
            )
        """)

        # Create FTS5 virtual table for full-text search
        await self.db.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS meeting_segments_fts USING fts5(
                text,
                content=meeting_segments,
                content_rowid=id
            )
        """)

        # Create triggers to keep FTS table in sync
        await self.db.execute("""
            CREATE TRIGGER IF NOT EXISTS meeting_segments_ai AFTER INSERT ON meeting_segments BEGIN
                INSERT INTO meeting_segments_fts(rowid, text) VALUES (new.id, new.text);
            END
        """)

        await self.db.execute("""
            CREATE TRIGGER IF NOT EXISTS meeting_segments_ad AFTER DELETE ON meeting_segments BEGIN
                DELETE FROM meeting_segments_fts WHERE rowid = old.id;
            END
        """)

        await self.db.execute("""
            CREATE TRIGGER IF NOT EXISTS meeting_segments_au AFTER UPDATE ON meeting_segments BEGIN
                UPDATE meeting_segments_fts SET text = new.text WHERE rowid = new.id;
            END
        """)

        # Create settings table
        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key VARCHAR(100) PRIMARY KEY,
                value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await self.db.commit()

        # Apply schema migrations for existing databases
        await self._apply_migrations()

    async def _apply_migrations(self):
        """Apply database schema migrations"""
        # Check if recording_type column exists
        cursor = await self.db.execute("PRAGMA table_info(meetings)")
        columns = await cursor.fetchall()
        column_names = [col[1] for col in columns]

        # Add missing columns for online meeting recording
        if 'recording_type' not in column_names:
            await self.db.execute(
                "ALTER TABLE meetings ADD COLUMN recording_type VARCHAR(20) DEFAULT 'microphone'"
            )

        if 'audio_path' not in column_names:
            await self.db.execute(
                "ALTER TABLE meetings ADD COLUMN audio_path VARCHAR(500)"
            )

        if 'source_application' not in column_names:
            await self.db.execute(
                "ALTER TABLE meetings ADD COLUMN source_application VARCHAR(100)"
            )

        if 'audio_device' not in column_names:
            await self.db.execute(
                "ALTER TABLE meetings ADD COLUMN audio_device VARCHAR(200)"
            )

        await self.db.commit()

    async def create_meeting(
        self,
        title: str,
        language: Optional[str] = None
    ) -> int:
        """
        Create a new meeting

        Args:
            title: Meeting title
            language: Language code

        Returns:
            Meeting ID
        """
        cursor = await self.db.execute(
            "INSERT INTO meetings (title, language) VALUES (?, ?)",
            (title, language)
        )
        await self.db.commit()
        return cursor.lastrowid

    async def update_meeting(
        self,
        meeting_id: int,
        duration_seconds: Optional[int] = None,
        language: Optional[str] = None
    ):
        """
        Update meeting metadata

        Args:
            meeting_id: Meeting ID
            duration_seconds: Total duration
            language: Detected language
        """
        updates = []
        params = []

        if duration_seconds is not None:
            updates.append("duration_seconds = ?")
            params.append(duration_seconds)

        if language is not None:
            updates.append("language = ?")
            params.append(language)

        if updates:
            params.append(meeting_id)
            await self.db.execute(
                f"UPDATE meetings SET {', '.join(updates)} WHERE id = ?",
                params
            )
            await self.db.commit()

    async def get_meeting(self, meeting_id: int) -> Optional[Dict[str, Any]]:
        """
        Get meeting by ID

        Args:
            meeting_id: Meeting ID

        Returns:
            Meeting data or None
        """
        cursor = await self.db.execute(
            """SELECT id, title, duration_seconds, language, recording_type,
                      audio_path, source_application, audio_device, created_at
               FROM meetings WHERE id = ?""",
            (meeting_id,)
        )
        row = await cursor.fetchone()

        if not row:
            return None

        return {
            "id": row[0],
            "title": row[1],
            "duration_seconds": row[2],
            "language": row[3],
            "recording_type": row[4],
            "audio_path": row[5],
            "source_application": row[6],
            "audio_device": row[7],
            "created_at": row[8]
        }

    async def create_meeting_segment(
        self,
        meeting_id: int,
        speaker_label: str,
        text: str,
        start_time: float,
        end_time: float,
        confidence: float = 0.0
    ) -> int:
        """
        Create a meeting segment

        Args:
            meeting_id: Meeting ID
            speaker_label: Speaker identifier
            text: Transcribed text
            start_time: Start timestamp
            end_time: End timestamp
            confidence: Confidence score

        Returns:
            Segment ID
        """
        cursor = await self.db.execute(
            """INSERT INTO meeting_segments
               (meeting_id, speaker_label, text, start_time, end_time, confidence)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (meeting_id, speaker_label, text, start_time, end_time, confidence)
        )
        await self.db.commit()
        return cursor.lastrowid

    async def get_meeting_segments(self, meeting_id: int) -> List[Dict[str, Any]]:
        """
        Get all segments for a meeting

        Args:
            meeting_id: Meeting ID

        Returns:
            List of segments ordered by start_time
        """
        cursor = await self.db.execute(
            """SELECT id, speaker_label, text, start_time, end_time, confidence
               FROM meeting_segments
               WHERE meeting_id = ?
               ORDER BY start_time ASC""",
            (meeting_id,)
        )
        rows = await cursor.fetchall()

        return [
            {
                "id": row[0],
                "speaker_label": row[1],
                "text": row[2],
                "start_time": row[3],
                "end_time": row[4],
                "confidence": row[5]
            }
            for row in rows
        ]

    async def list_meetings(
        self,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        List all meetings

        Args:
            limit: Max meetings to return
            offset: Pagination offset

        Returns:
            List of meetings
        """
        cursor = await self.db.execute(
            """SELECT id, title, duration_seconds, language, recording_type,
                      audio_path, source_application, audio_device, created_at
               FROM meetings
               ORDER BY created_at DESC
               LIMIT ? OFFSET ?""",
            (limit, offset)
        )
        rows = await cursor.fetchall()

        return [
            {
                "id": row[0],
                "title": row[1],
                "duration_seconds": row[2],
                "language": row[3],
                "recording_type": row[4],
                "audio_path": row[5],
                "source_application": row[6],
                "audio_device": row[7],
                "created_at": row[8]
            }
            for row in rows
        ]

    async def search_meetings(self, query: str) -> List[Dict[str, Any]]:
        """
        Full-text search across meeting transcripts

        Args:
            query: Search query

        Returns:
            List of matching segments with meeting info
        """
        cursor = await self.db.execute(
            """SELECT
                   ms.id, ms.meeting_id, ms.speaker_label, ms.text,
                   ms.start_time, ms.end_time,
                   m.title, m.created_at
               FROM meeting_segments_fts fts
               JOIN meeting_segments ms ON fts.rowid = ms.id
               JOIN meetings m ON ms.meeting_id = m.id
               WHERE meeting_segments_fts MATCH ?
               ORDER BY rank
               LIMIT 50""",
            (query,)
        )
        rows = await cursor.fetchall()

        return [
            {
                "segment_id": row[0],
                "meeting_id": row[1],
                "speaker_label": row[2],
                "text": row[3],
                "start_time": row[4],
                "end_time": row[5],
                "meeting_title": row[6],
                "meeting_created_at": row[7]
            }
            for row in rows
        ]

    async def execute(self, query: str, params=None):
        """
        Execute arbitrary SQL query

        Args:
            query: SQL query
            params: Query parameters

        Returns:
            Cursor result
        """
        if params:
            result = await self.db.execute(query, params)
        else:
            result = await self.db.execute(query)
        await self.db.commit()
        return result

    async def close(self):
        """Close database connection"""
        if self.db:
            await self.db.close()
