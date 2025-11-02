"""
Database Initialization Utility

Handles database setup, migrations, and health checks for Transcriber app.
"""

import os
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from utils.database import Database

logger = logging.getLogger(__name__)


class DatabaseInitializer:
    """Manages database initialization and health checks"""

    def __init__(self):
        self.db: Optional[Database] = None
        self.db_path: Optional[str] = None

    def get_database_path(self) -> str:
        """
        Get the database file path

        Returns:
            Path to database file in ~/Documents/Transcriber/transcriber.db
        """
        # Get user's Documents directory
        home = Path.home()
        documents = home / "Documents"

        # Create Transcriber directory
        transcriber_dir = documents / "Transcriber"
        transcriber_dir.mkdir(parents=True, exist_ok=True)

        # Database file path
        db_path = transcriber_dir / "transcriber.db"

        return str(db_path)

    async def initialize_database(self) -> Database:
        """
        Initialize database with migrations and default settings

        Returns:
            Initialized Database instance

        Raises:
            Exception: If database initialization fails
        """
        try:
            # Get database path
            self.db_path = self.get_database_path()

            # Check if database exists (for logging purposes)
            db_exists = os.path.exists(self.db_path)

            if db_exists:
                logger.info(f"Opening existing database: {self.db_path}")
            else:
                logger.info(f"Creating new database: {self.db_path}")

            # Create database instance
            self.db = Database(db_path=self.db_path)

            # Initialize tables and run migrations
            await self.db.initialize()

            # Seed default settings if new database
            if not db_exists:
                await self._seed_default_settings()

            logger.info("Database initialized successfully")

            return self.db

        except Exception as e:
            logger.error(f"Failed to initialize database: {e}", exc_info=True)
            raise Exception(f"Database initialization failed: {str(e)}") from e

    async def _seed_default_settings(self):
        """Seed database with default settings"""
        try:
            default_settings = {
                "default_language": "auto",
                "enable_ai_editing": "false",
                "auto_record_enabled": "false",
                "auto_record_threshold_db": "-40.0",
                "auto_record_silence_timeout": "300",
                "theme": "system",
                "hotkey": "Ctrl+Shift+D"
            }

            for key, value in default_settings.items():
                await self.db.execute(
                    "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                    (key, value)
                )

            logger.info("Default settings seeded")

        except Exception as e:
            logger.warning(f"Failed to seed default settings: {e}")
            # Non-critical error, continue

    async def check_database_health(self) -> Dict[str, Any]:
        """
        Check database health status

        Returns:
            Health status dictionary with connection state and metrics
        """
        if not self.db:
            return {
                "status": "unhealthy",
                "error": "Database not initialized",
                "connected": False
            }

        try:
            # Test database connection with a simple query
            cursor = await self.db.execute("SELECT COUNT(*) FROM meetings")
            result = await cursor.fetchone()
            meeting_count = result[0] if result else 0

            # Get database file size
            db_size_bytes = os.path.getsize(self.db_path) if self.db_path else 0
            db_size_mb = round(db_size_bytes / (1024 * 1024), 2)

            return {
                "status": "healthy",
                "connected": True,
                "database_path": self.db_path,
                "database_size_mb": db_size_mb,
                "meeting_count": meeting_count
            }

        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {
                "status": "unhealthy",
                "connected": False,
                "error": str(e)
            }

    async def close(self):
        """Close database connection"""
        if self.db:
            await self.db.close()
            logger.info("Database connection closed")


# Global database initializer instance
_db_initializer: Optional[DatabaseInitializer] = None


def get_db_initializer() -> DatabaseInitializer:
    """
    Get global database initializer instance

    Returns:
        DatabaseInitializer singleton
    """
    global _db_initializer
    if _db_initializer is None:
        _db_initializer = DatabaseInitializer()
    return _db_initializer
