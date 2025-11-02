"""
Settings Service - Manages application settings

Provides settings management with defaults and validation.
"""

from typing import Optional, Dict, Any
from utils.database import Database
import json


class SettingsService:
    """Manages application settings in database"""

    # Default settings
    DEFAULTS = {
        # LLM Configuration
        "llm_provider": "lm_studio",  # lm_studio, openai, anthropic, custom
        "llm_api_key": "",
        "llm_base_url": "http://localhost:1234/v1",
        "llm_model_name": "llama-3.2-3b-instruct",

        # Audio Settings
        "default_microphone_device": None,
        "default_loopback_device": None,
        "sample_rate": "16000",  # 16kHz or 48000
        "audio_quality": "75",  # 0-100 slider

        # Auto-Detection Settings
        "auto_detection_enabled": True,
        "detection_threshold_db": "-40",
        "silence_timeout_minutes": "5",
        "minimum_duration_seconds": "3",

        # Language Settings
        "default_language": "auto",  # en, ar, auto
        "ui_language": "en",
        "enable_code_switching": True,

        # Storage Settings
        "audio_file_location": "",  # Will default to user data dir
        "database_location": "transcriber.db",

        # Hotkey Settings
        "hotkey": "Ctrl+Shift+Space",
    }

    def __init__(self, database: Database):
        """
        Initialize settings service

        Args:
            database: Database instance
        """
        self.db = database

    async def get_all_settings(self) -> Dict[str, Any]:
        """
        Get all settings with defaults for missing values

        Returns:
            Dictionary of all settings
        """
        settings = self.DEFAULTS.copy()

        # Load from database
        cursor = await self.db.execute(
            "SELECT key, value FROM settings"
        )
        rows = await cursor.fetchall()

        # Override defaults with database values
        for row in rows:
            key, value = row
            # Parse JSON values
            try:
                settings[key] = json.loads(value)
            except (json.JSONDecodeError, TypeError):
                settings[key] = value

        return settings

    async def get_setting(self, key: str) -> Any:
        """
        Get a single setting value

        Args:
            key: Setting key

        Returns:
            Setting value or default
        """
        cursor = await self.db.execute(
            "SELECT value FROM settings WHERE key = ?",
            (key,)
        )
        row = await cursor.fetchone()

        if row:
            try:
                return json.loads(row[0])
            except (json.JSONDecodeError, TypeError):
                return row[0]

        return self.DEFAULTS.get(key)

    async def update_settings(self, settings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update multiple settings

        Args:
            settings: Dictionary of settings to update

        Returns:
            Updated settings dictionary
        """
        # Validate settings
        validated_settings = self._validate_settings(settings)

        # Update database
        for key, value in validated_settings.items():
            # Convert to JSON string for storage
            value_str = json.dumps(value) if not isinstance(value, str) else value

            await self.db.execute(
                """INSERT INTO settings (key, value, updated_at)
                   VALUES (?, ?, CURRENT_TIMESTAMP)
                   ON CONFLICT(key) DO UPDATE SET
                   value = excluded.value,
                   updated_at = CURRENT_TIMESTAMP""",
                (key, value_str)
            )

        await self.db.db.commit()

        # Return all settings
        return await self.get_all_settings()

    async def update_setting(self, key: str, value: Any) -> Any:
        """
        Update a single setting

        Args:
            key: Setting key
            value: Setting value

        Returns:
            Updated value
        """
        # Validate single setting
        validated = self._validate_settings({key: value})

        if key in validated:
            value_str = json.dumps(validated[key]) if not isinstance(validated[key], str) else validated[key]

            await self.db.execute(
                """INSERT INTO settings (key, value, updated_at)
                   VALUES (?, ?, CURRENT_TIMESTAMP)
                   ON CONFLICT(key) DO UPDATE SET
                   value = excluded.value,
                   updated_at = CURRENT_TIMESTAMP""",
                (key, value_str)
            )

            await self.db.db.commit()

            return validated[key]

        return value

    async def test_llm_connection(self) -> Dict[str, Any]:
        """
        Test LLM connection with current settings

        Returns:
            Test result with status and message
        """
        settings = await self.get_all_settings()

        try:
            # Import LLM client
            from core.llm_client import LLMClient

            # Create client with settings
            client = LLMClient(
                provider=settings["llm_provider"],
                api_key=settings["llm_api_key"],
                base_url=settings["llm_base_url"],
                model_name=settings["llm_model_name"]
            )

            # Test with simple prompt
            response = await client.adjust_tone(
                text="Test",
                tone="professional",
                context="Testing connection"
            )

            if response:
                return {
                    "status": "success",
                    "message": "LLM connection successful",
                    "model": settings["llm_model_name"]
                }
            else:
                return {
                    "status": "error",
                    "message": "No response from LLM"
                }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Connection failed: {str(e)}"
            }

    async def get_storage_usage(self) -> Dict[str, Any]:
        """
        Get storage usage statistics

        Returns:
            Storage usage information
        """
        import os

        settings = await self.get_all_settings()
        audio_location = settings.get("audio_file_location", "")
        db_location = settings.get("database_location", "transcriber.db")

        total_size = 0
        file_count = 0

        # Calculate audio files size
        if audio_location and os.path.exists(audio_location):
            for root, dirs, files in os.walk(audio_location):
                for file in files:
                    if file.endswith(('.wav', '.mp3', '.flac', '.m4a')):
                        file_path = os.path.join(root, file)
                        try:
                            total_size += os.path.getsize(file_path)
                            file_count += 1
                        except:
                            pass

        # Add database size
        if os.path.exists(db_location):
            try:
                total_size += os.path.getsize(db_location)
            except:
                pass

        # Format size
        size_mb = total_size / (1024 * 1024)
        size_gb = size_mb / 1024

        if size_gb >= 1:
            size_str = f"{size_gb:.2f} GB"
        else:
            size_str = f"{size_mb:.2f} MB"

        return {
            "total_bytes": total_size,
            "total_size": size_str,
            "audio_files": file_count
        }

    async def clear_old_recordings(self, days_old: int = 30) -> Dict[str, Any]:
        """
        Clear recordings older than specified days

        Args:
            days_old: Delete recordings older than this many days

        Returns:
            Deletion summary
        """
        from datetime import datetime, timedelta
        import os

        cutoff_date = datetime.now() - timedelta(days=days_old)

        # Get old meetings
        cursor = await self.db.execute(
            """SELECT id, audio_path FROM meetings
               WHERE created_at < ? AND audio_path IS NOT NULL""",
            (cutoff_date.isoformat(),)
        )
        old_meetings = await cursor.fetchall()

        deleted_count = 0
        freed_bytes = 0

        for meeting_id, audio_path in old_meetings:
            # Delete audio file
            if audio_path and os.path.exists(audio_path):
                try:
                    file_size = os.path.getsize(audio_path)
                    os.remove(audio_path)
                    freed_bytes += file_size
                    deleted_count += 1
                except:
                    pass

            # Delete meeting from database
            await self.db.execute(
                "DELETE FROM meetings WHERE id = ?",
                (meeting_id,)
            )

        await self.db.db.commit()

        freed_mb = freed_bytes / (1024 * 1024)

        return {
            "deleted_count": deleted_count,
            "freed_space": f"{freed_mb:.2f} MB",
            "freed_bytes": freed_bytes
        }

    def _validate_settings(self, settings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate settings values

        Args:
            settings: Settings to validate

        Returns:
            Validated settings
        """
        validated = {}

        for key, value in settings.items():
            # Skip unknown keys
            if key not in self.DEFAULTS:
                continue

            # Validate specific settings
            if key == "llm_provider":
                if value in ["lm_studio", "openai", "anthropic", "custom"]:
                    validated[key] = value

            elif key == "sample_rate":
                if str(value) in ["16000", "48000"]:
                    validated[key] = str(value)

            elif key == "audio_quality":
                try:
                    quality = int(value)
                    if 0 <= quality <= 100:
                        validated[key] = str(quality)
                except (ValueError, TypeError):
                    pass

            elif key == "detection_threshold_db":
                try:
                    threshold = float(value)
                    if -60 <= threshold <= -20:
                        validated[key] = str(threshold)
                except (ValueError, TypeError):
                    pass

            elif key == "silence_timeout_minutes":
                try:
                    timeout = int(value)
                    if 1 <= timeout <= 30:
                        validated[key] = str(timeout)
                except (ValueError, TypeError):
                    pass

            elif key == "minimum_duration_seconds":
                try:
                    duration = int(value)
                    if 1 <= duration <= 10:
                        validated[key] = str(duration)
                except (ValueError, TypeError):
                    pass

            elif key == "default_language":
                if value in ["en", "ar", "auto"]:
                    validated[key] = value

            elif key == "ui_language":
                if value in ["en", "ar"]:
                    validated[key] = value

            elif key in ["auto_detection_enabled", "enable_code_switching"]:
                validated[key] = bool(value)

            else:
                # Accept as-is for other settings
                validated[key] = value

        return validated
