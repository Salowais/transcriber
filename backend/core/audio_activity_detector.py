"""
Audio Activity Detector

Detects when audio is actively playing from meeting applications.
Used for automatic meeting recording.
"""

import numpy as np
import time
from typing import Optional, Callable
from collections import deque


class AudioActivityDetector:
    """Detect audio activity for automatic meeting recording"""

    def __init__(
        self,
        threshold_db: float = -40.0,
        min_duration_seconds: float = 3.0,
        silence_timeout_seconds: float = 300.0,  # 5 minutes
        sample_window_seconds: float = 1.0
    ):
        """
        Initialize audio activity detector

        Args:
            threshold_db: Audio level threshold in dB (default: -40dB)
            min_duration_seconds: Minimum audio duration to trigger (default: 3s)
            silence_timeout_seconds: Silence duration before auto-stop (default: 5min)
            sample_window_seconds: Window for averaging audio levels (default: 1s)
        """
        self.threshold_db = threshold_db
        self.min_duration_seconds = min_duration_seconds
        self.silence_timeout_seconds = silence_timeout_seconds
        self.sample_window_seconds = sample_window_seconds

        # State tracking
        self.is_active = False
        self.activity_start_time: Optional[float] = None
        self.last_activity_time: Optional[float] = None
        self.audio_level_history = deque(maxlen=int(sample_window_seconds * 10))  # 10 samples/sec

        # Callbacks
        self.on_activity_start: Optional[Callable] = None
        self.on_activity_stop: Optional[Callable] = None

    def process_audio(self, audio_chunk: np.ndarray) -> dict:
        """
        Process audio chunk and detect activity

        Args:
            audio_chunk: Audio samples (numpy array)

        Returns:
            Dict with detection status and metrics
        """
        # Calculate RMS level
        rms = np.sqrt(np.mean(audio_chunk ** 2))

        # Convert to dB
        if rms > 0:
            db_level = 20 * np.log10(rms)
        else:
            db_level = -100  # Very quiet

        # Add to history
        self.audio_level_history.append({
            'time': time.time(),
            'db': db_level
        })

        # Calculate average level over window
        if len(self.audio_level_history) > 0:
            avg_db = np.mean([sample['db'] for sample in self.audio_level_history])
        else:
            avg_db = -100

        current_time = time.time()
        is_audio_present = avg_db > self.threshold_db

        # State machine for activity detection
        if is_audio_present:
            self.last_activity_time = current_time

            if not self.is_active:
                # Check if audio has been sustained long enough
                if self.activity_start_time is None:
                    self.activity_start_time = current_time
                elif (current_time - self.activity_start_time) >= self.min_duration_seconds:
                    # Trigger activity start
                    self.is_active = True
                    if self.on_activity_start:
                        self.on_activity_start()
            else:
                # Already active, keep going
                pass
        else:
            # No audio detected
            if self.is_active:
                # Check if silence has lasted too long
                silence_duration = current_time - self.last_activity_time
                if silence_duration >= self.silence_timeout_seconds:
                    # Trigger activity stop
                    self.is_active = False
                    self.activity_start_time = None
                    if self.on_activity_stop:
                        self.on_activity_stop(silence_duration)
            else:
                # Not active, reset start time if no audio
                if self.activity_start_time is not None:
                    inactive_duration = current_time - self.activity_start_time
                    if inactive_duration > self.min_duration_seconds * 2:
                        # Reset if audio didn't sustain
                        self.activity_start_time = None

        return {
            'is_active': self.is_active,
            'current_db': db_level,
            'average_db': avg_db,
            'threshold_db': self.threshold_db,
            'silence_duration': (current_time - self.last_activity_time) if self.last_activity_time else None,
            'activity_duration': (current_time - self.activity_start_time) if self.activity_start_time else None
        }

    def reset(self):
        """Reset detector state"""
        self.is_active = False
        self.activity_start_time = None
        self.last_activity_time = None
        self.audio_level_history.clear()

    def set_threshold(self, threshold_db: float):
        """
        Update detection threshold

        Args:
            threshold_db: New threshold in dB
        """
        self.threshold_db = threshold_db

    def set_silence_timeout(self, timeout_seconds: float):
        """
        Update silence timeout

        Args:
            timeout_seconds: New timeout in seconds
        """
        self.silence_timeout_seconds = timeout_seconds

    def get_calibration_level(self, duration_seconds: float = 5.0) -> float:
        """
        Get average ambient noise level for calibration

        Args:
            duration_seconds: Duration to measure

        Returns:
            Average dB level
        """
        levels = [sample['db'] for sample in self.audio_level_history]
        if levels:
            return np.mean(levels)
        return -100

    def auto_calibrate(self, margin_db: float = 10.0):
        """
        Auto-calibrate threshold based on ambient noise

        Args:
            margin_db: Margin above ambient noise (default: 10dB)
        """
        ambient_level = self.get_calibration_level()
        if ambient_level > -90:  # Valid measurement
            self.threshold_db = ambient_level + margin_db
            return self.threshold_db
        return None
