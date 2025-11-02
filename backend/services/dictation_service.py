"""
Dictation Service - Hotkey mode transcription

Handles fast, real-time transcription for hotkey dictation.
Optimized for <200ms P95 latency.
"""

from typing import Optional, Dict, Any
# Use mock transcription pipeline for testing
# from core.transcription import TranscriptionPipeline
from core.transcription_pipeline_mock import TranscriptionPipeline
from core.llm_client import LLMClient
# Use mock microphone for testing
# from core.microphone_capture import MicrophoneCapture
from core.microphone_capture_mock import MicrophoneCapture


class DictationService:
    """Service for hotkey dictation mode"""

    def __init__(
        self,
        transcription_pipeline: TranscriptionPipeline,
        llm_client: LLMClient
    ):
        """
        Initialize dictation service

        Args:
            transcription_pipeline: WhisperX pipeline
            llm_client: LLM client for tone adjustment
        """
        self.pipeline = transcription_pipeline
        self.llm = llm_client
        self.microphone = MicrophoneCapture(samplerate=16000, channels=1)
        self.is_recording = False

    def list_microphones(self) -> list:
        """
        List available microphone devices

        Returns:
            List of microphone devices
        """
        return self.microphone.list_microphones()

    def get_default_microphone(self) -> Optional[dict]:
        """
        Get default microphone device

        Returns:
            Default microphone info
        """
        return self.microphone.get_default_microphone()

    def start_recording(self, device_id: Optional[int] = None):
        """
        Start recording from microphone

        Args:
            device_id: Microphone device ID (None = default)
        """
        if self.is_recording:
            raise RuntimeError("Recording already in progress")

        self.microphone.start_recording(device_id=device_id)
        self.is_recording = True

    def stop_recording(self) -> bytes:
        """
        Stop recording and return audio bytes

        Returns:
            Audio data as bytes
        """
        if not self.is_recording:
            raise RuntimeError("No recording in progress")

        audio_bytes = self.microphone.stop_recording()
        self.is_recording = False
        return audio_bytes

    def get_recording_duration(self) -> float:
        """
        Get current recording duration

        Returns:
            Duration in seconds
        """
        return self.microphone.get_recording_duration()

    def cancel_recording(self):
        """Cancel recording without processing"""
        if self.is_recording:
            self.microphone.cancel_recording()
            self.is_recording = False

    async def process_audio(
        self,
        audio_data: bytes,
        language: Optional[str] = None,
        enable_ai_editing: bool = False,
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process dictation audio

        Args:
            audio_data: Raw audio bytes
            language: Target language (auto-detect if None)
            enable_ai_editing: Apply AI tone adjustment
            context: Active window name for context-aware editing

        Returns:
            {
                "text": str,
                "language": str,
                "confidence": float,
                "processing_time_ms": int
            }
        """
        # 1. Transcribe audio
        result = await self.pipeline.transcribe(
            audio_data=audio_data,
            language=language,
            batch_size=16  # Optimize for speed
        )

        original_text = result["text"]

        # 2. Optional: AI tone adjustment
        if enable_ai_editing and original_text:
            edited_text = await self.llm.adjust_tone(
                text=original_text,
                context=context
            )
            result["text"] = edited_text
            result["original_text"] = original_text  # Preserve original

        return {
            "text": result["text"],
            "language": result["language"],
            "confidence": result["confidence"],
            "processing_time_ms": result["processing_time_ms"]
        }

    async def record_and_transcribe(
        self,
        language: Optional[str] = None,
        enable_ai_editing: bool = False,
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Stop recording and transcribe audio

        Args:
            language: Target language (auto-detect if None)
            enable_ai_editing: Apply AI tone adjustment
            context: Active window name for context-aware editing

        Returns:
            Transcription result with text and metadata
        """
        # Stop recording and get audio
        audio_bytes = self.stop_recording()

        # Process audio through transcription pipeline
        return await self.process_audio(
            audio_data=audio_bytes,
            language=language,
            enable_ai_editing=enable_ai_editing,
            context=context
        )
