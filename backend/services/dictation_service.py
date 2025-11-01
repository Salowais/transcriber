"""
Dictation Service - Hotkey mode transcription

Handles fast, real-time transcription for hotkey dictation.
Optimized for <200ms P95 latency.
"""

from typing import Optional, Dict, Any
from core.transcription import TranscriptionPipeline
from core.llm_client import LLMClient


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
