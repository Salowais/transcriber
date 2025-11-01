"""
Speaker Diarization using Pyannote.audio

Identifies different speakers in audio recordings.
"""

from typing import List, Dict, Any
import torch
from pyannote.audio import Pipeline


class SpeakerDiarizer:
    """Speaker diarization using Pyannote.audio"""

    def __init__(self, device: str = None):
        """
        Initialize diarization pipeline

        Args:
            device: Device to run on (cuda/cpu) - auto-detect if None
        """
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.pipeline = None

    async def initialize(self):
        """Load Pyannote pipeline (called on startup)"""
        print("📦 Loading Pyannote speaker diarization model...")

        # Load pretrained pipeline
        # NOTE: Requires HuggingFace token for pyannote models
        # Set HF_TOKEN environment variable
        self.pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            use_auth_token=True  # Reads from HF_TOKEN env var
        )

        # Move to device
        if self.device == "cuda":
            self.pipeline.to(torch.device("cuda"))

        print("✅ Pyannote diarization loaded")

    async def diarize(self, audio_data: bytes) -> List[Dict[str, Any]]:
        """
        Perform speaker diarization

        Args:
            audio_data: Raw audio bytes

        Returns:
            List of speaker segments:
            [
                {"speaker": "SPEAKER_00", "start": 0.5, "end": 3.2},
                {"speaker": "SPEAKER_01", "start": 3.5, "end": 7.1},
                ...
            ]
        """
        # Convert bytes to audio file format Pyannote expects
        audio_file = self._bytes_to_audio_file(audio_data)

        # Run diarization
        diarization = self.pipeline(audio_file)

        # Convert to list of segments
        segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append({
                "speaker": speaker,
                "start": turn.start,
                "end": turn.end
            })

        return segments

    def _bytes_to_audio_file(self, audio_data: bytes):
        """
        Convert audio bytes to temporary file for Pyannote

        Args:
            audio_data: Raw audio bytes

        Returns:
            Path to temporary audio file
        """
        import tempfile
        import io
        import soundfile as sf

        # Create temporary file
        temp_file = tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False
        )

        # Load audio from bytes
        audio, sr = sf.read(io.BytesIO(audio_data))

        # Write to temp file
        sf.write(temp_file.name, audio, sr)

        return temp_file.name
