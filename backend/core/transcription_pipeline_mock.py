"""
Mock Transcription Pipeline for Testing

This mock version allows the app to run without requiring the large ML models.
Replace with real transcription_pipeline.py when models are installed.
"""
import logging
from typing import Dict, List, Optional
import numpy as np

logger = logging.getLogger(__name__)


class TranscriptionPipeline:
    """Mock transcription pipeline that returns fake results."""

    def __init__(self, model: str = "large-v3", device: str = "cpu"):
        """Initialize mock pipeline."""
        self.model = model
        self.device = device
        self.is_loaded = True
        logger.info(f"[MOCK] Initialized TranscriptionPipeline with model={model}, device={device}")

    async def initialize(self):
        """Mock async initialization."""
        logger.info("[MOCK] Async initialization")
        self.is_loaded = True

    def load_models(self):
        """Mock model loading."""
        logger.info("[MOCK] Models already loaded")
        self.is_loaded = True

    def transcribe(
        self,
        audio: np.ndarray,
        language: Optional[str] = None,
        return_timestamps: bool = True
    ) -> Dict:
        """
        Mock transcription - returns fake transcription result.

        Args:
            audio: Audio data as numpy array
            language: Language code (e.g., 'en', 'ar')
            return_timestamps: Whether to return word-level timestamps

        Returns:
            Dict with 'segments' containing mock transcription
        """
        logger.info(f"[MOCK] Transcribing audio of length {len(audio)} samples (language={language})")

        # Calculate approximate duration in seconds
        duration = len(audio) / 16000  # Assuming 16kHz sample rate

        # Return mock transcription
        if language == 'ar':
            text = "هذا نص تجريبي للاختبار. يتم استخدام نموذج وهمي حاليًا."
        else:
            text = "This is mock transcription for testing. Using mock model currently."

        return {
            "segments": [
                {
                    "start": 0.0,
                    "end": min(duration, 5.0),
                    "text": text,
                    "words": [
                        {
                            "word": word,
                            "start": i * 0.5,
                            "end": (i + 1) * 0.5,
                            "score": 0.95
                        }
                        for i, word in enumerate(text.split()[:10])
                    ]
                }
            ],
            "language": language or "en"
        }

    def transcribe_with_diarization(
        self,
        audio: np.ndarray,
        language: Optional[str] = None
    ) -> Dict:
        """
        Mock transcription with speaker diarization.

        Args:
            audio: Audio data as numpy array
            language: Language code

        Returns:
            Dict with 'segments' containing mock transcription with speaker labels
        """
        logger.info(f"[MOCK] Transcribing with diarization (length={len(audio)} samples)")

        # Calculate approximate duration
        duration = len(audio) / 48000  # Assuming 48kHz for system audio

        # Return mock segments with speaker labels
        if language == 'ar':
            segments = [
                {
                    "start": 0.0,
                    "end": min(duration / 2, 3.0),
                    "text": "مرحبا، كيف حالك اليوم؟",
                    "speaker": "SPEAKER_00"
                },
                {
                    "start": min(duration / 2, 3.0),
                    "end": min(duration, 6.0),
                    "text": "أنا بخير، شكرا لك.",
                    "speaker": "SPEAKER_01"
                }
            ]
        else:
            segments = [
                {
                    "start": 0.0,
                    "end": min(duration / 2, 3.0),
                    "text": "Hello, how are you today?",
                    "speaker": "SPEAKER_00"
                },
                {
                    "start": min(duration / 2, 3.0),
                    "end": min(duration, 6.0),
                    "text": "I'm doing well, thank you.",
                    "speaker": "SPEAKER_01"
                }
            ]

        return {
            "segments": segments,
            "language": language or "en"
        }

    def detect_language(self, audio: np.ndarray) -> str:
        """
        Mock language detection.

        Args:
            audio: Audio data

        Returns:
            Detected language code
        """
        logger.info("[MOCK] Detecting language (returning 'en')")
        return "en"

    def cleanup(self):
        """Mock cleanup."""
        logger.info("[MOCK] Cleanup called")
        self.is_loaded = False
