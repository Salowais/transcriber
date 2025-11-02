"""
Mock Microphone Capture for Testing

Simulates microphone recording without requiring audio hardware/libraries.
"""
import logging
import numpy as np
from typing import Optional

logger = logging.getLogger(__name__)


class MicrophoneCapture:
    """Mock microphone capture for testing."""

    def __init__(self, samplerate: int = 16000, channels: int = 1):
        """Initialize mock microphone capture."""
        self.samplerate = samplerate
        self.channels = channels
        self.is_recording = False
        self._audio_buffer = []
        logger.info(f"[MOCK] Initialized MicrophoneCapture (samplerate={samplerate}, channels={channels})")

    @staticmethod
    def list_microphones():
        """Return list of mock microphones."""
        logger.info("[MOCK] Listing microphones")
        return [
            {"id": 0, "name": "Mock Microphone 1", "channels": 1},
            {"id": 1, "name": "Mock Microphone 2", "channels": 2}
        ]

    def start_recording(self, device_id: Optional[int] = None):
        """Start mock recording."""
        logger.info(f"[MOCK] Starting recording (device_id={device_id})")
        self.is_recording = True
        self._audio_buffer = []
        # Simulate 2 seconds of audio
        duration_seconds = 2
        num_samples = int(self.samplerate * duration_seconds)
        mock_audio = np.random.randn(num_samples).astype(np.float32) * 0.1
        self._audio_buffer = mock_audio.tolist()

    def stop_recording(self) -> bytes:
        """Stop mock recording and return WAV bytes."""
        logger.info("[MOCK] Stopping recording")
        self.is_recording = False

        # Convert buffer to numpy array
        audio_data = np.array(self._audio_buffer, dtype=np.float32)

        # Convert to 16-bit PCM
        audio_int16 = (audio_data * 32767).astype(np.int16)

        # Create a simple WAV header
        import io
        import struct

        buffer = io.BytesIO()

        # WAV header
        num_channels = self.channels
        sample_width = 2  # 16-bit
        num_frames = len(audio_int16)

        buffer.write(b'RIFF')
        buffer.write(struct.pack('<I', 36 + num_frames * num_channels * sample_width))
        buffer.write(b'WAVE')
        buffer.write(b'fmt ')
        buffer.write(struct.pack('<I', 16))  # fmt chunk size
        buffer.write(struct.pack('<H', 1))   # PCM format
        buffer.write(struct.pack('<H', num_channels))
        buffer.write(struct.pack('<I', self.samplerate))
        buffer.write(struct.pack('<I', self.samplerate * num_channels * sample_width))
        buffer.write(struct.pack('<H', num_channels * sample_width))
        buffer.write(struct.pack('<H', sample_width * 8))
        buffer.write(b'data')
        buffer.write(struct.pack('<I', num_frames * num_channels * sample_width))
        buffer.write(audio_int16.tobytes())

        return buffer.getvalue()

    def get_audio_level(self) -> float:
        """Get current audio level (0.0 to 1.0)."""
        if not self.is_recording or not self._audio_buffer:
            return 0.0

        # Calculate RMS of recent samples
        recent_samples = self._audio_buffer[-1000:] if len(self._audio_buffer) > 1000 else self._audio_buffer
        rms = np.sqrt(np.mean(np.array(recent_samples) ** 2))
        return min(rms * 10, 1.0)  # Scale to 0-1 range
