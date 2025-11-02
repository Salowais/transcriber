"""
Online Meeting Service - Record and transcribe online meetings

Captures system audio from Zoom, Teams, Google Meet, etc.
Provides real-time transcription with speaker diarization.
"""

from core.system_audio_capture import SystemAudioCapture
# Use mock transcription pipeline for testing
# from core.transcription import TranscriptionPipeline
from core.transcription_pipeline_mock import TranscriptionPipeline
# Use mock diarization for testing
# from core.diarization import SpeakerDiarizer
from core.diarization_mock import SpeakerDiarizer
from core.audio_activity_detector import AudioActivityDetector
from utils.database import Database
from utils.audio_export import AudioExporter
import asyncio
import time
import numpy as np
from typing import Optional, Dict, Any, List
import io
import soundfile as sf
from datetime import datetime


class OnlineMeetingService:
    """Service for recording and transcribing online meetings"""

    def __init__(
        self,
        transcription_pipeline: TranscriptionPipeline,
        diarizer: SpeakerDiarizer,
        database: Database,
        websocket_manager=None
    ):
        self.audio_capture = SystemAudioCapture()
        self.pipeline = transcription_pipeline
        self.diarizer = diarizer
        self.db = database
        self.websocket_manager = websocket_manager
        self.audio_exporter = AudioExporter()

        self.active_meeting_id: Optional[int] = None
        self.is_recording = False
        self.audio_buffer: List[np.ndarray] = []
        self.full_audio: List[np.ndarray] = []  # For final diarization
        self.recording_device_name: Optional[str] = None

        # Auto-detection
        self.auto_record_enabled = False
        self.is_monitoring = False
        self.activity_detector: Optional[AudioActivityDetector] = None
        self.monitoring_device_id: Optional[int] = None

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

        # Get device name
        devices = self.get_available_devices()
        device = next((d for d in devices if d['id'] == device_id), None)
        self.recording_device_name = device['name'] if device else f"Device {device_id}"

        # Update recording type and device info
        await self.db.execute(
            """UPDATE meetings
               SET recording_type = ?, audio_device = ?
               WHERE id = ?""",
            ("system_audio", self.recording_device_name, meeting_id)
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

        # Save audio file
        audio_path = None
        if self.full_audio:
            # Combine all audio chunks
            full_audio_array = np.concatenate(self.full_audio)

            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"meeting_{self.active_meeting_id}_{timestamp}"

            # Save as WebM/Opus (small size, good quality)
            try:
                audio_path = self.audio_exporter.save_webm_opus(
                    full_audio_array,
                    samplerate=48000,
                    filename=filename
                )
                print(f"Audio saved: {audio_path}")
            except Exception as e:
                print(f"WebM export failed, falling back to WAV: {e}")
                # Fallback to WAV if WebM export fails
                audio_path = self.audio_exporter.save_wav(
                    full_audio_array,
                    samplerate=48000,
                    filename=filename
                )

            # Run speaker diarization on full audio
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

        # Update with duration and audio path
        await self.db.execute(
            """UPDATE meetings
               SET duration_seconds = ?, audio_path = ?
               WHERE id = ?""",
            (int(duration), audio_path, self.active_meeting_id)
        )

        meeting_id = self.active_meeting_id
        self.active_meeting_id = None

        return {
            "meeting_id": meeting_id,
            "duration_seconds": int(duration),
            "word_count": word_count,
            "speaker_count": speakers,
            "audio_path": audio_path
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
        if self.websocket_manager and self.active_meeting_id:
            await self.websocket_manager.send_transcript(
                self.active_meeting_id,
                {
                    "type": "transcript_segment",
                    "text": segment.get("text", ""),
                    "timestamp": segment.get("timestamp", time.time()),
                    "confidence": segment.get("confidence", 0.0)
                }
            )

    async def enable_auto_recording(
        self,
        device_id: int,
        threshold_db: float = -40.0,
        silence_timeout_seconds: float = 300.0
    ) -> dict:
        """
        Enable automatic meeting detection and recording

        Args:
            device_id: Loopback device ID to monitor
            threshold_db: Audio level threshold for detection
            silence_timeout_seconds: Silence duration before auto-stop

        Returns:
            Status dict
        """
        if self.is_monitoring:
            return {"status": "already_monitoring"}

        # Initialize activity detector
        self.activity_detector = AudioActivityDetector(
            threshold_db=threshold_db,
            min_duration_seconds=3.0,
            silence_timeout_seconds=silence_timeout_seconds
        )

        # Set callbacks
        self.activity_detector.on_activity_start = self._on_activity_detected
        self.activity_detector.on_activity_stop = self._on_activity_stopped

        self.monitoring_device_id = device_id
        self.auto_record_enabled = True
        self.is_monitoring = True

        # Start monitoring audio
        def monitor_callback(audio_chunk):
            """Monitor audio for activity"""
            if self.activity_detector:
                status = self.activity_detector.process_audio(audio_chunk)

                # Send status update via WebSocket if monitoring
                if self.websocket_manager:
                    asyncio.create_task(self.websocket_manager.send_transcript(
                        -1,  # Use -1 for monitoring status
                        {
                            "type": "monitoring_status",
                            "is_active": status['is_active'],
                            "average_db": status['average_db'],
                            "threshold_db": status['threshold_db']
                        }
                    ))

        # Start audio capture for monitoring
        self.audio_capture.start_capture(
            device_id=device_id,
            callback=monitor_callback,
            samplerate=48000,
            channels=2
        )

        return {
            "status": "monitoring_enabled",
            "device_id": device_id,
            "threshold_db": threshold_db,
            "silence_timeout": silence_timeout_seconds
        }

    async def disable_auto_recording(self) -> dict:
        """
        Disable automatic meeting detection

        Returns:
            Status dict
        """
        if not self.is_monitoring:
            return {"status": "not_monitoring"}

        self.auto_record_enabled = False
        self.is_monitoring = False

        # Stop audio capture if not recording
        if not self.is_recording:
            self.audio_capture.stop_capture()

        if self.activity_detector:
            self.activity_detector.reset()
            self.activity_detector = None

        return {"status": "monitoring_disabled"}

    async def calibrate_threshold(self, duration_seconds: float = 5.0) -> dict:
        """
        Auto-calibrate detection threshold based on ambient noise

        Args:
            duration_seconds: Duration to measure ambient noise

        Returns:
            Calibration result
        """
        if not self.activity_detector:
            return {"status": "error", "message": "Monitoring not enabled"}

        # Wait and collect samples
        await asyncio.sleep(duration_seconds)

        # Auto-calibrate
        new_threshold = self.activity_detector.auto_calibrate(margin_db=10.0)

        if new_threshold:
            return {
                "status": "calibrated",
                "threshold_db": new_threshold
            }
        else:
            return {
                "status": "failed",
                "message": "Not enough audio data"
            }

    def _on_activity_detected(self):
        """Callback when audio activity is detected"""
        print("🎤 Audio activity detected - starting recording...")

        # Start recording automatically
        if self.auto_record_enabled and not self.is_recording:
            asyncio.create_task(self._auto_start_recording())

    def _on_activity_stopped(self, silence_duration: float):
        """Callback when audio activity stops"""
        print(f"🔇 Audio activity stopped (silence: {silence_duration:.1f}s) - stopping recording...")

        # Stop recording automatically
        if self.auto_record_enabled and self.is_recording:
            asyncio.create_task(self._auto_stop_recording())

    async def _auto_start_recording(self):
        """Auto-start recording when activity detected"""
        try:
            # Create meeting title with timestamp
            title = f"Auto Meeting {time.strftime('%Y-%m-%d %H:%M')}"

            # Start recording
            meeting_id = await self.start_recording(
                device_id=self.monitoring_device_id,
                title=title,
                language=None  # Auto-detect
            )

            # Notify via WebSocket
            if self.websocket_manager:
                await self.websocket_manager.send_transcript(
                    meeting_id,
                    {
                        "type": "auto_recording_started",
                        "meeting_id": meeting_id,
                        "title": title
                    }
                )

        except Exception as e:
            print(f"Auto-start recording failed: {e}")

    async def _auto_stop_recording(self):
        """Auto-stop recording when activity ends"""
        try:
            # Stop recording
            summary = await self.stop_recording()

            # Notify via WebSocket
            if self.websocket_manager and summary:
                await self.websocket_manager.send_transcript(
                    summary['meeting_id'],
                    {
                        "type": "auto_recording_stopped",
                        "summary": summary
                    }
                )

        except Exception as e:
            print(f"Auto-stop recording failed: {e}")
