"""
Meeting Service - Long-form transcription with speaker diarization

Handles meeting recordings with:
- Speaker diarization
- Timestamped segments
- Database storage
"""

from typing import Optional, Dict, Any, List
import time
from datetime import datetime

# Use mock transcription pipeline for testing
# from core.transcription import TranscriptionPipeline
from core.transcription_pipeline_mock import TranscriptionPipeline
from core.llm_client import LLMClient
# Use mock diarization for testing
# from core.diarization import SpeakerDiarizer
from core.diarization_mock import SpeakerDiarizer
from utils.database import Database


class MeetingService:
    """Service for meeting transcription mode"""

    def __init__(
        self,
        transcription_pipeline: TranscriptionPipeline,
        llm_client: LLMClient,
        database: Database
    ):
        """
        Initialize meeting service

        Args:
            transcription_pipeline: WhisperX pipeline
            llm_client: LLM client (optional for meetings)
            database: Database instance (injected)
        """
        self.pipeline = transcription_pipeline
        self.llm = llm_client
        self.diarizer = SpeakerDiarizer()
        self.db = database

        # Active meetings (in-memory state)
        self.active_meetings: Dict[int, Dict[str, Any]] = {}

    async def start_meeting(
        self,
        title: Optional[str] = None,
        language: Optional[str] = None
    ) -> int:
        """
        Start a new meeting recording

        Args:
            title: Meeting title
            language: Expected language (auto-detect if None)

        Returns:
            Meeting ID
        """
        # Create meeting in database
        meeting_id = await self.db.create_meeting(
            title=title or f"Meeting {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            language=language or "auto"
        )

        # Track active meeting
        self.active_meetings[meeting_id] = {
            "start_time": time.time(),
            "audio_chunks": [],
            "language": language
        }

        return meeting_id

    async def process_audio_chunk(
        self,
        meeting_id: int,
        audio_data: bytes
    ):
        """
        Process audio chunk from ongoing meeting

        Args:
            meeting_id: Active meeting ID
            audio_data: Audio chunk bytes
        """
        if meeting_id not in self.active_meetings:
            raise ValueError(f"Meeting {meeting_id} not active")

        # Store audio chunk for later processing
        self.active_meetings[meeting_id]["audio_chunks"].append(audio_data)

        # TODO: For real-time transcription, process incrementally
        # For now, we'll process all audio when meeting stops

    async def stop_meeting(self, meeting_id: int):
        """
        Stop meeting and process complete transcript

        Args:
            meeting_id: Meeting ID to stop
        """
        if meeting_id not in self.active_meetings:
            raise ValueError(f"Meeting {meeting_id} not active")

        meeting_data = self.active_meetings[meeting_id]

        # Combine audio chunks
        full_audio = b"".join(meeting_data["audio_chunks"])

        # 1. Transcribe with word-level timestamps
        language = meeting_data["language"] or "auto"

        transcription = await self.pipeline.transcribe_with_alignment(
            audio_data=full_audio,
            language=language if language != "auto" else None
        )

        # 2. Speaker diarization
        diarization = await self.diarizer.diarize(full_audio)

        # 3. Merge transcription with speaker labels
        segments = self._merge_transcription_and_diarization(
            transcription["segments"],
            diarization
        )

        # 4. Save segments to database
        for segment in segments:
            await self.db.create_meeting_segment(
                meeting_id=meeting_id,
                speaker_label=segment["speaker"],
                text=segment["text"],
                start_time=segment["start"],
                end_time=segment["end"],
                confidence=segment.get("confidence", 0.0)
            )

        # 5. Update meeting metadata
        duration = time.time() - meeting_data["start_time"]
        await self.db.update_meeting(
            meeting_id=meeting_id,
            duration_seconds=int(duration),
            language=transcription["language"]
        )

        # Clean up active meeting
        del self.active_meetings[meeting_id]

    async def get_transcript(self, meeting_id: int) -> Optional[Dict[str, Any]]:
        """
        Get complete meeting transcript

        Args:
            meeting_id: Meeting ID

        Returns:
            Meeting transcript with segments
        """
        meeting = await self.db.get_meeting(meeting_id)
        if not meeting:
            return None

        segments = await self.db.get_meeting_segments(meeting_id)

        return {
            "meeting_id": meeting_id,
            "title": meeting["title"],
            "duration_seconds": meeting["duration_seconds"],
            "language": meeting["language"],
            "created_at": meeting["created_at"],
            "segments": [
                {
                    "speaker_label": seg["speaker_label"],
                    "text": seg["text"],
                    "start_time": seg["start_time"],
                    "end_time": seg["end_time"],
                    "confidence": seg["confidence"]
                }
                for seg in segments
            ]
        }

    async def list_meetings(
        self,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        List all meetings

        Args:
            limit: Max meetings to return
            offset: Pagination offset

        Returns:
            List of meeting summaries
        """
        return await self.db.list_meetings(limit=limit, offset=offset)

    def _merge_transcription_and_diarization(
        self,
        transcription_segments: List[Dict],
        diarization_segments: List[Dict]
    ) -> List[Dict[str, Any]]:
        """
        Merge transcription segments with speaker labels

        Args:
            transcription_segments: Segments from WhisperX
            diarization_segments: Speaker labels from Pyannote

        Returns:
            Merged segments with speaker labels
        """
        merged = []

        for trans_seg in transcription_segments:
            # Find overlapping speaker segment
            start = trans_seg.get("start", 0)
            end = trans_seg.get("end", 0)

            speaker = self._find_speaker_at_time(
                diarization_segments,
                start,
                end
            )

            merged.append({
                "speaker": speaker or "SPEAKER_UNKNOWN",
                "text": trans_seg["text"],
                "start": start,
                "end": end,
                "confidence": trans_seg.get("score", 0.0)
            })

        return merged

    def _find_speaker_at_time(
        self,
        diarization_segments: List[Dict],
        start: float,
        end: float
    ) -> Optional[str]:
        """
        Find speaker label for given time range

        Args:
            diarization_segments: Speaker segments
            start: Start time
            end: End time

        Returns:
            Speaker label (e.g., "SPEAKER_00")
        """
        # Find segment with maximum overlap
        max_overlap = 0
        best_speaker = None

        for diarz_seg in diarization_segments:
            seg_start = diarz_seg.get("start", 0)
            seg_end = diarz_seg.get("end", 0)

            # Calculate overlap
            overlap_start = max(start, seg_start)
            overlap_end = min(end, seg_end)
            overlap = max(0, overlap_end - overlap_start)

            if overlap > max_overlap:
                max_overlap = overlap
                best_speaker = diarz_seg.get("speaker")

        return best_speaker
