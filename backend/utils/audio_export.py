"""
Audio Export Utilities

Handles saving audio recordings in various formats.
"""

import os
import numpy as np
import soundfile as sf
from pathlib import Path
from typing import Optional
from pydub import AudioSegment
import io


class AudioExporter:
    """Export audio in various formats"""

    def __init__(self, output_dir: str = None):
        """
        Initialize audio exporter

        Args:
            output_dir: Directory to save audio files
        """
        if output_dir is None:
            # Default to ~/Documents/Transcriber/meetings/
            home = Path.home()
            output_dir = home / "Documents" / "Transcriber" / "meetings"

        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save_wav(
        self,
        audio_data: np.ndarray,
        samplerate: int,
        filename: str
    ) -> str:
        """
        Save audio as WAV file

        Args:
            audio_data: Audio samples (numpy array)
            samplerate: Sample rate
            filename: Output filename (without extension)

        Returns:
            Path to saved file
        """
        output_path = self.output_dir / f"{filename}.wav"
        sf.write(str(output_path), audio_data, samplerate)
        return str(output_path)

    def save_webm_opus(
        self,
        audio_data: np.ndarray,
        samplerate: int,
        filename: str
    ) -> str:
        """
        Save audio as WebM with Opus codec

        Args:
            audio_data: Audio samples (numpy array)
            samplerate: Sample rate
            filename: Output filename (without extension)

        Returns:
            Path to saved file
        """
        # First save as WAV temporarily
        temp_wav = io.BytesIO()
        sf.write(temp_wav, audio_data, samplerate, format='WAV')
        temp_wav.seek(0)

        # Convert to WebM/Opus using pydub
        audio = AudioSegment.from_wav(temp_wav)

        output_path = self.output_dir / f"{filename}.webm"

        # Export as WebM with Opus codec
        audio.export(
            str(output_path),
            format="webm",
            codec="libopus",
            parameters=[
                "-b:a", "64k",  # 64 kbps bitrate (good quality, small size)
                "-vbr", "on",   # Variable bitrate
                "-compression_level", "10"  # Max compression
            ]
        )

        return str(output_path)

    def save_mp3(
        self,
        audio_data: np.ndarray,
        samplerate: int,
        filename: str,
        bitrate: str = "128k"
    ) -> str:
        """
        Save audio as MP3

        Args:
            audio_data: Audio samples (numpy array)
            samplerate: Sample rate
            filename: Output filename (without extension)
            bitrate: MP3 bitrate (default: 128k)

        Returns:
            Path to saved file
        """
        # First save as WAV temporarily
        temp_wav = io.BytesIO()
        sf.write(temp_wav, audio_data, samplerate, format='WAV')
        temp_wav.seek(0)

        # Convert to MP3 using pydub
        audio = AudioSegment.from_wav(temp_wav)

        output_path = self.output_dir / f"{filename}.mp3"

        # Export as MP3
        audio.export(
            str(output_path),
            format="mp3",
            bitrate=bitrate
        )

        return str(output_path)

    def get_file_size(self, filepath: str) -> int:
        """
        Get file size in bytes

        Args:
            filepath: Path to file

        Returns:
            File size in bytes
        """
        return os.path.getsize(filepath)

    def format_file_size(self, size_bytes: int) -> str:
        """
        Format file size in human-readable format

        Args:
            size_bytes: Size in bytes

        Returns:
            Formatted size string
        """
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
