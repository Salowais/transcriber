"""
Transcription Pipeline using WhisperX

Provides fast, accurate transcription with language detection and Arabic support.
"""

import torch
import whisperx
from typing import Optional, Dict, Any
import time


class TranscriptionPipeline:
    """WhisperX-based transcription pipeline"""

    def __init__(self, model_name: str = "large-v3", device: Optional[str] = None):
        """
        Initialize transcription pipeline

        Args:
            model_name: Whisper model to use (large-v3 recommended for Arabic)
            device: Device to run on (cuda/cpu) - auto-detect if None
        """
        self.model_name = model_name
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.compute_type = "float16" if self.device == "cuda" else "int8"

        self.model = None
        self.align_model = None
        self.align_metadata = None

    async def initialize(self):
        """Load Whisper model (called on startup)"""
        print(f"📦 Loading Whisper {self.model_name} on {self.device}...")

        # Load Whisper model
        self.model = whisperx.load_model(
            self.model_name,
            self.device,
            compute_type=self.compute_type,
            language=None  # Support multi-language
        )

        print("✅ Whisper model loaded")

    async def transcribe(
        self,
        audio_data: bytes,
        language: Optional[str] = None,
        batch_size: int = 16
    ) -> Dict[str, Any]:
        """
        Transcribe audio to text

        Args:
            audio_data: Raw audio bytes
            language: Target language (ar, en, etc.) - auto-detect if None
            batch_size: Batch size for processing (higher = faster)

        Returns:
            {
                "text": str,
                "language": str,
                "segments": List[dict],
                "confidence": float,
                "processing_time_ms": int
            }
        """
        start_time = time.time()

        # Convert bytes to audio array (whisperx expects this format)
        audio = self._bytes_to_audio(audio_data)

        # Transcribe
        result = self.model.transcribe(
            audio,
            batch_size=batch_size,
            language=language  # None = auto-detect
        )

        # Extract text and metadata
        text = result.get("text", "").strip()
        detected_language = result.get("language", language or "unknown")
        segments = result.get("segments", [])

        # Calculate average confidence
        confidences = [seg.get("score", 0) for seg in segments if "score" in seg]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        processing_time_ms = int((time.time() - start_time) * 1000)

        return {
            "text": text,
            "language": detected_language,
            "segments": segments,
            "confidence": avg_confidence,
            "processing_time_ms": processing_time_ms
        }

    async def transcribe_with_alignment(
        self,
        audio_data: bytes,
        language: str
    ) -> Dict[str, Any]:
        """
        Transcribe with word-level timestamps (for meeting mode)

        Args:
            audio_data: Raw audio bytes
            language: Language code (required for alignment)

        Returns:
            Same as transcribe() but with word-level timestamps
        """
        # First transcribe
        result = await self.transcribe(audio_data, language=language)

        # Load alignment model if not loaded
        if self.align_model is None or self.align_metadata is None:
            self.align_model, self.align_metadata = whisperx.load_align_model(
                language_code=language,
                device=self.device
            )

        # Convert bytes to audio
        audio = self._bytes_to_audio(audio_data)

        # Align
        aligned_result = whisperx.align(
            result["segments"],
            self.align_model,
            self.align_metadata,
            audio,
            self.device,
            return_char_alignments=False
        )

        result["segments"] = aligned_result["segments"]
        result["word_segments"] = aligned_result.get("word_segments", [])

        return result

    def _bytes_to_audio(self, audio_data: bytes):
        """
        Convert audio bytes to numpy array format expected by WhisperX

        Args:
            audio_data: Raw audio bytes

        Returns:
            Audio array (float32, 16kHz)
        """
        import io
        import soundfile as sf
        import numpy as np

        # Load audio from bytes
        audio, sr = sf.read(io.BytesIO(audio_data))

        # Convert to mono if stereo
        if len(audio.shape) > 1:
            audio = audio.mean(axis=1)

        # Resample to 16kHz if needed
        if sr != 16000:
            import librosa
            audio = librosa.resample(audio, orig_sr=sr, target_sr=16000)

        # Convert to float32
        audio = audio.astype(np.float32)

        return audio

    def detect_language(self, audio_data: bytes) -> str:
        """
        Detect language from audio

        Args:
            audio_data: Raw audio bytes

        Returns:
            Language code (ar, en, etc.)
        """
        audio = self._bytes_to_audio(audio_data)

        # Whisper can detect language
        result = self.model.transcribe(
            audio,
            batch_size=1,
            language=None  # Auto-detect
        )

        return result.get("language", "unknown")
