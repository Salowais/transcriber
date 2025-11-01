"""
Online Meeting Service - Record and transcribe online meetings

Captures system audio from Zoom, Teams, Google Meet, etc.
Provides real-time transcription with speaker diarization.
"""

from core.system_audio_capture import SystemAudioCapture
from core.transcription import TranscriptionPipeline
from core.diarization import SpeakerDiarizer
from utils.database import Database
import asyncio
import time
import numpy as np
from typing import Optional, Dict, Any, List
import io
import soundfile as sf


class OnlineMeetingService:
    """Service for recording and transcribing online meetings"""

    def __init__(
        self,
        transcription_pipeline: TranscriptionPipeline,
        diarizer: SpeakerDiarizer,
        database: Database
    ):
        self.audio_capture = SystemAudioCapture()
        self.pipeline = transcription_pipeline
        self.diarizer = diarizer
        self.db = database

        self.active_meeting_id: Optional[int] = None
        self.is_recording = False
        self.audio_buffer: List[np.ndarray] = []
        self.full_audio: List[np.ndarray] = []  # For final diarization

    def get_available_devices(self) -> List[Dict]:
        """
        Get list of available loopback devices

        Returns:
            List of devices with id, name, channels, samplerate
        """
        return self.audio_capture.list_loopback_devices()

    async def start_recording(
        self,
        device_id: int,
        title: Optional[str] = None,
        language: Optional[str] = None
    ) -> int:
        """
        Start recording online meeting

        Args:
            device_id: Loopback device ID
            title: Meeting title
            language: Expected language (auto-detect if None)

        Returns:
            Meeting ID
        """
        # Create meeting in database
        meeting_id = await self.db.create_meeting(
            title=title or f"Online Meeting {time.strftime('%Y-%m-%d %H:%M')}",
            language=language or "auto"
        )

        # Update recording type
        await self.db.execute(
            "UPDATE meetings SET recording_type = ? WHERE id = ?",
            ("system_audio", meeting_id)
        )

        self.active_meeting_id = meeting_id
        self.is_recording = True
        self.audio_buffer = []
        self.full_audio = []

        # Start audio capture
        def audio_callback(audio_chunk):
            """Store audio chunks for transcription"""
            self.audio_buffer.append(audio_chunk)
            self.full_audio.append(audio_chunk)

        self.audio_capture.start_capture(
            device_id=device_id,
            callback=audio_callback,
            samplerate=48000,
            channels=2
        )

        # Start background transcription task
        asyncio.create_task(self._transcription_loop())

        return meeting_id

    async def _transcription_loop(self):
        """
        Background task: transcribe audio every 3 seconds

        This provides real-time transcription during the meeting.
        """
        while self.is_recording:
            await asyncio.sleep(3)  # Process every 3 seconds

            # Get 3-second chunk from buffer
            audio_chunk = self.audio_capture.get_audio_chunk(
                duration_seconds=3.0,
                samplerate=48000
            )

            if audio_chunk is not None and len(audio_chunk) > 0:
                # Convert to bytes for transcription pipeline
                audio_bytes = self._numpy_to_bytes(audio_chunk, samplerate=48000)

                # Transcribe
                try:
                    result = await self.pipeline.transcribe(
                        audio_data=audio_bytes,
                        language=None,  # Auto-detect
                        batch_size=16
                    )

                    if result['text'].strip():
                        # Save segment to database (without speaker label yet)
                        await self.db.create_meeting_segment(
                            meeting_id=self.active_meeting_id,
                            speaker_label="SPEAKER_UNKNOWN",
                            text=result['text'],
                            start_time=time.time(),
                            end_time=time.time() + 3.0,
                            confidence=result['confidence']
                        )

                        # Emit event to frontend (WebSocket)
                        await self._emit_transcript_segment({
                            "meeting_id": self.active_meeting_id,
                            "text": result['text'],
                            "timestamp": time.time(),
                            "confidence": result['confidence']
                        })

                except Exception as e:
                    print(f"Transcription error: {e}")

    async def stop_recording(self) -> Dict[str, Any]:
        """
        Stop recording and finalize transcript

        Returns:
            Meeting summary with stats
        """
        self.is_recording = False

        # Stop audio capture
        self.audio_capture.stop_capture()

        # Process any remaining audio
        remaining_audio = self.audio_capture.get_audio_chunk()
        if remaining_audio is not None and len(remaining_audio) > 0:
            audio_bytes = self._numpy_to_bytes(remaining_audio, samplerate=48000)
            try:
                result = await self.pipeline.transcribe(audio_bytes)
                if result['text'].strip():
                    await self.db.create_meeting_segment(
                        meeting_id=self.active_meeting_id,
                        speaker_label="SPEAKER_UNKNOWN",
                        text=result['text'],
                        start_time=time.time(),
                        end_time=time.time(),
                        confidence=result['confidence']
                    )
            except Exception as e:
                print(f"Final transcription error: {e}")

        # Run speaker diarization on full audio
        if self.full_audio:
            await self._run_diarization()

        # Get meeting stats
        segments = await self.db.get_meeting_segments(self.active_meeting_id)
        word_count = sum(len(seg['text'].split()) for seg in segments)
        speakers = len(set(seg['speaker_label'] for seg in segments))

        # Update meeting metadata
        duration = sum(
            seg['end_time'] - seg['start_time']
            for seg in segments
        )
        await self.db.update_meeting(
            meeting_id=self.active_meeting_id,
            duration_seconds=int(duration)
        )

        meeting_id = self.active_meeting_id
        self.active_meeting_id = None

        return {
            "meeting_id": meeting_id,
            "duration_seconds": int(duration),
            "word_count": word_count,
            "speaker_count": speakers
        }

    async def _run_diarization(self):
        """
        Run speaker diarization on full meeting audio

        Updates speaker labels in database segments.
        """
        try:
            # Combine all audio chunks
            full_audio_array = np.concatenate(self.full_audio)

            # Convert to bytes
            audio_bytes = self._numpy_to_bytes(full_audio_array, samplerate=48000)

            # Run diarization
            diarization_segments = await self.diarizer.diarize(audio_bytes)

            # Get all transcript segments
            transcript_segments = await self.db.get_meeting_segments(self.active_meeting_id)

            # Match speakers to transcript segments
            for seg in transcript_segments:
                # Find speaker at this timestamp
                speaker = self._find_speaker_at_time(
                    diarization_segments,
                    seg['start_time'],
                    seg['end_time']
                )

                if speaker:
                    # Update speaker label
                    await self.db.execute(
                        "UPDATE meeting_segments SET speaker_label = ? WHERE id = ?",
                        (speaker, seg['id'])
                    )

        except Exception as e:
            print(f"Diarization error: {e}")
            # Continue without speaker labels

    def _find_speaker_at_time(
        self,
        diarization_segments: List[Dict],
        start: float,
        end: float
    ) -> Optional[str]:
        """
        Find speaker label for given time range

        Args:
            diarization_segments: Speaker segments from Pyannote
            start: Start time
            end: End time

        Returns:
            Speaker label (e.g., "SPEAKER_00")
        """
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

    def _numpy_to_bytes(self, audio_array: np.ndarray, samplerate: int) -> bytes:
        """
        Convert numpy audio array to bytes

        Args:
            audio_array: Audio samples
            samplerate: Sample rate

        Returns:
            Audio bytes in WAV format
        """
        buffer = io.BytesIO()
        sf.write(buffer, audio_array, samplerate, format='WAV')
        buffer.seek(0)
        return buffer.read()

    async def _emit_transcript_segment(self, segment: Dict[str, Any]):
        """
        Emit transcript segment to frontend via WebSocket

        Args:
            segment: Transcript segment data
        """
        # TODO: Implement WebSocket emission
        # This will be connected to FastAPI WebSocket endpoint
        pass
