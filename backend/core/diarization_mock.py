"""
Mock Speaker Diarization for Testing

Simulates speaker diarization without requiring Pyannote models.
"""
import logging
import numpy as np
from typing import List, Dict

logger = logging.getLogger(__name__)


class SpeakerDiarizer:
    """Mock speaker diarization for testing."""

    def __init__(self, hf_token: str = ""):
        """Initialize mock diarizer."""
        self.hf_token = hf_token
        self.is_loaded = False
        logger.info("[MOCK] Initialized SpeakerDiarizer")

    def load_model(self):
        """Mock model loading."""
        logger.info("[MOCK] Loading diarization model")
        self.is_loaded = True

    def diarize(self, audio: np.ndarray, num_speakers: int = None) -> List[Dict]:
        """
        Mock speaker diarization.

        Args:
            audio: Audio data
            num_speakers: Optional number of speakers

        Returns:
            List of segments with speaker labels
        """
        logger.info(f"[MOCK] Diarizing audio of length {len(audio)} samples")

        # Calculate duration
        duration = len(audio) / 48000  # Assuming 48kHz

        # Return mock segments
        segments = []

        # Alternate between 2 speakers every 3 seconds
        current_time = 0.0
        speaker_id = 0

        while current_time < duration:
            segment_duration = min(3.0, duration - current_time)
            segments.append({
                "start": current_time,
                "end": current_time + segment_duration,
                "speaker": f"SPEAKER_{speaker_id:02d}"
            })
            current_time += segment_duration
            speaker_id = (speaker_id + 1) % (num_speakers or 2)

        return segments

    def cleanup(self):
        """Mock cleanup."""
        logger.info("[MOCK] Cleanup called")
        self.is_loaded = False
