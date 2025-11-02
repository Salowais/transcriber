"""
Microphone Audio Capture for Hotkey Dictation Mode

Captures audio from the default microphone in real-time with push-to-talk functionality.
Optimized for Whisper transcription (16kHz mono).
"""

import sounddevice as sd
import numpy as np
from typing import Optional, Callable, List
import queue
import threading
import io
import soundfile as sf


class MicrophoneCapture:
    """Capture audio from microphone for push-to-talk dictation"""

    def __init__(self, samplerate: int = 16000, channels: int = 1):
        """
        Initialize microphone capture

        Args:
            samplerate: Sample rate in Hz (16000 recommended for Whisper)
            channels: Number of channels (1 for mono)
        """
        self.samplerate = samplerate
        self.channels = channels
        self.stream = None
        self.audio_buffer = []
        self.is_recording = False
        self._lock = threading.Lock()

    def list_microphones(self) -> List[dict]:
        """
        List available microphone devices

        Returns:
            List of microphone devices with id, name, and channels
        """
        devices = sd.query_devices()
        microphones = []

        for idx, device in enumerate(devices):
            # Only include input devices
            if device['max_input_channels'] > 0:
                microphones.append({
                    'id': idx,
                    'name': device['name'],
                    'channels': device['max_input_channels'],
                    'samplerate': int(device['default_samplerate']),
                    'is_default': idx == sd.default.device[0]
                })

        return microphones

    def get_default_microphone(self) -> Optional[dict]:
        """
        Get default microphone device

        Returns:
            Default microphone info or None
        """
        microphones = self.list_microphones()
        for mic in microphones:
            if mic['is_default']:
                return mic

        # If no default found, return first microphone
        return microphones[0] if microphones else None

    def start_recording(
        self,
        device_id: Optional[int] = None,
        callback: Optional[Callable[[np.ndarray], None]] = None
    ):
        """
        Start recording from microphone

        Args:
            device_id: Microphone device ID (None = default)
            callback: Optional callback for each audio chunk
        """
        if self.is_recording:
            raise RuntimeError("Recording already in progress")

        self.is_recording = True
        self.audio_buffer = []

        def audio_callback(indata, frames, time_info, status):
            """Called by sounddevice for each audio block"""
            if status:
                print(f"[MicrophoneCapture] Audio callback status: {status}")

            if not self.is_recording:
                return

            # Convert to mono if needed
            if indata.shape[1] > 1:
                mono = indata.mean(axis=1)
            else:
                mono = indata[:, 0]

            # Store in buffer
            with self._lock:
                self.audio_buffer.append(mono.copy())

            # Call user callback if provided
            if callback:
                callback(mono)

        # Create input stream
        self.stream = sd.InputStream(
            device=device_id,
            channels=self.channels,
            samplerate=self.samplerate,
            callback=audio_callback,
            blocksize=1024,  # Smaller blocksize for lower latency
            dtype=np.float32
        )

        self.stream.start()

    def stop_recording(self) -> bytes:
        """
        Stop recording and return audio as bytes

        Returns:
            Audio data as WAV bytes
        """
        if not self.is_recording:
            raise RuntimeError("No recording in progress")

        self.is_recording = False

        # Stop and close stream
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

        # Get audio data
        with self._lock:
            if not self.audio_buffer:
                raise RuntimeError("No audio data recorded")

            # Concatenate all audio chunks
            audio_data = np.concatenate(self.audio_buffer)
            self.audio_buffer = []

        # Convert to bytes (WAV format)
        return self._audio_to_bytes(audio_data)

    def get_recording_duration(self) -> float:
        """
        Get current recording duration in seconds

        Returns:
            Duration in seconds
        """
        with self._lock:
            if not self.audio_buffer:
                return 0.0

            total_samples = sum(len(chunk) for chunk in self.audio_buffer)
            return total_samples / self.samplerate

    def cancel_recording(self):
        """Cancel recording without returning audio data"""
        if not self.is_recording:
            return

        self.is_recording = False

        # Stop and close stream
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

        # Clear buffer
        with self._lock:
            self.audio_buffer = []

    def _audio_to_bytes(self, audio_data: np.ndarray) -> bytes:
        """
        Convert audio numpy array to WAV bytes

        Args:
            audio_data: Audio as numpy array (float32)

        Returns:
            Audio as WAV bytes
        """
        # Create in-memory WAV file
        buffer = io.BytesIO()

        # Write WAV file to buffer
        sf.write(
            buffer,
            audio_data,
            self.samplerate,
            format='WAV',
            subtype='PCM_16'
        )

        # Get bytes
        buffer.seek(0)
        return buffer.read()

    def test_microphone(self, duration: float = 3.0) -> bytes:
        """
        Test microphone by recording for specified duration

        Args:
            duration: Recording duration in seconds

        Returns:
            Recorded audio as bytes
        """
        import time

        print(f"Testing microphone for {duration} seconds...")
        print("Recording...")

        self.start_recording()
        time.sleep(duration)
        audio_bytes = self.stop_recording()

        print(f"Recording complete! Captured {len(audio_bytes)} bytes")

        return audio_bytes


def test_list_microphones():
    """Test function to list available microphones"""
    capture = MicrophoneCapture()
    microphones = capture.list_microphones()

    if not microphones:
        print("No microphones found!")
        return

    print(f"Found {len(microphones)} microphone(s):\n")
    for mic in microphones:
        default_marker = " [DEFAULT]" if mic['is_default'] else ""
        print(f"  ID: {mic['id']}{default_marker}")
        print(f"  Name: {mic['name']}")
        print(f"  Channels: {mic['channels']}")
        print(f"  Sample Rate: {mic['samplerate']} Hz")
        print()


def test_microphone_recording():
    """Test function to record from default microphone"""
    capture = MicrophoneCapture()

    print("Recording from default microphone for 3 seconds...")
    audio_bytes = capture.test_microphone(duration=3.0)

    # Save to file for verification
    with open("test_recording.wav", "wb") as f:
        f.write(audio_bytes)

    print("Saved to test_recording.wav")


if __name__ == "__main__":
    print("=== Microphone Devices ===")
    test_list_microphones()

    print("\n=== Test Recording ===")
    test_microphone_recording()
