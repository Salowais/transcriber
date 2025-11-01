"""
System Audio Capture using sounddevice loopback

Captures system audio output (what the user hears) for recording online meetings.
Works with Zoom, Teams, Google Meet, etc.
"""

import sounddevice as sd
import numpy as np
from typing import Callable, Optional, List, Dict
import queue
import threading


class SystemAudioCapture:
    """Capture system audio via loopback device"""

    def __init__(self):
        self.stream = None
        self.audio_queue = queue.Queue()
        self.is_capturing = False

    def list_loopback_devices(self) -> List[Dict]:
        """
        Find available loopback audio devices

        Returns:
            List of loopback devices with id, name, channels, samplerate
        """
        devices = sd.query_devices()
        loopback = []

        for idx, device in enumerate(devices):
            if device['max_input_channels'] == 0:
                continue  # Skip output-only devices

            name_lower = device['name'].lower()

            # Platform-specific loopback device names
            loopback_keywords = [
                # Windows
                'stereo mix', 'what u hear', 'loopback',
                # macOS
                'blackhole', 'soundflower',
                # Linux
                'monitor'
            ]

            if any(keyword in name_lower for keyword in loopback_keywords):
                loopback.append({
                    'id': idx,
                    'name': device['name'],
                    'channels': device['max_input_channels'],
                    'samplerate': int(device['default_samplerate'])
                })

        return loopback

    def start_capture(
        self,
        device_id: int,
        callback: Optional[Callable[[np.ndarray], None]] = None,
        samplerate: int = 48000,
        channels: int = 2
    ):
        """
        Start capturing system audio

        Args:
            device_id: Device ID from list_loopback_devices()
            callback: Optional callback for each audio chunk
            samplerate: Sample rate (default: 48000 Hz)
            channels: Number of channels (default: 2 for stereo)
        """
        self.is_capturing = True

        def audio_callback(indata, frames, time_info, status):
            """Called by sounddevice for each audio block"""
            if status:
                print(f"Audio callback status: {status}")

            if not self.is_capturing:
                return

            # Convert stereo to mono (average channels)
            if indata.shape[1] == 2:
                mono = indata.mean(axis=1)
            else:
                mono = indata[:, 0]

            # Add to queue for buffering
            self.audio_queue.put(mono.copy())

            # Call user callback if provided
            if callback:
                callback(mono)

        # Create input stream
        self.stream = sd.InputStream(
            device=device_id,
            channels=channels,
            samplerate=samplerate,
            callback=audio_callback,
            blocksize=4096
        )

        self.stream.start()

    def stop_capture(self):
        """Stop audio capture"""
        self.is_capturing = False

        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

    def get_audio_chunk(self, duration_seconds: float = 3.0, samplerate: int = 48000) -> Optional[np.ndarray]:
        """
        Get buffered audio chunk

        Args:
            duration_seconds: Length of audio to retrieve
            samplerate: Sample rate of audio

        Returns:
            Audio chunk as numpy array, or None if insufficient data
        """
        samples_needed = int(samplerate * duration_seconds)
        chunk = []

        # Collect audio from queue until we have enough
        while len(chunk) < samples_needed:
            try:
                data = self.audio_queue.get(timeout=0.1)
                chunk.extend(data)
            except queue.Empty:
                break

        if not chunk:
            return None

        # Return exactly the requested duration
        return np.array(chunk[:samples_needed])

    def clear_buffer(self):
        """Clear audio buffer queue"""
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break


def test_loopback_devices():
    """Test function to list available loopback devices"""
    capture = SystemAudioCapture()
    devices = capture.list_loopback_devices()

    if not devices:
        print("No loopback devices found!")
        print("\nWindows: Enable 'Stereo Mix' in Sound settings")
        print("macOS: Install BlackHole virtual audio device")
        print("Linux: Use PulseAudio monitor source")
        return

    print(f"Found {len(devices)} loopback device(s):\n")
    for device in devices:
        print(f"  ID: {device['id']}")
        print(f"  Name: {device['name']}")
        print(f"  Channels: {device['channels']}")
        print(f"  Sample Rate: {device['samplerate']} Hz")
        print()


if __name__ == "__main__":
    test_loopback_devices()
