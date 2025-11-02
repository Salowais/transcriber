"""
Transcriber Backend - FastAPI Entry Point

Provides REST API for:
- Hotkey dictation mode
- Meeting transcription mode
- LLM integration (tone adjustment)
- Settings management
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uvicorn
import asyncio
import json
import logging
import sys

# Use mock transcription pipeline for testing without ML models
# from core.transcription import TranscriptionPipeline
from core.transcription_pipeline_mock import TranscriptionPipeline
from core.llm_client import LLMClient
from services.dictation_service import DictationService
from services.meeting_service import MeetingService
from services.settings_service import SettingsService
from utils.db_init import get_db_initializer
from utils.database import Database

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Transcriber API",
    description="AI-powered voice-to-text transcription with Arabic support",
    version="0.1.0"
)

# CORS middleware for Electron frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify Electron origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
transcription_pipeline = None
llm_client = None
dictation_service = None
meeting_service = None
online_meeting_service = None
settings_service = None
database = None
db_initializer = None

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, meeting_id: int):
        await websocket.accept()
        if meeting_id not in self.active_connections:
            self.active_connections[meeting_id] = []
        self.active_connections[meeting_id].append(websocket)

    def disconnect(self, websocket: WebSocket, meeting_id: int):
        if meeting_id in self.active_connections:
            self.active_connections[meeting_id].remove(websocket)
            if not self.active_connections[meeting_id]:
                del self.active_connections[meeting_id]

    async def send_transcript(self, meeting_id: int, data: dict):
        if meeting_id in self.active_connections:
            for connection in self.active_connections[meeting_id]:
                try:
                    await connection.send_json(data)
                except:
                    pass

manager = ConnectionManager()


@app.on_event("startup")
async def startup_event():
    """Initialize ML models and services on startup"""
    global transcription_pipeline, llm_client, dictation_service, meeting_service, settings_service, database, db_initializer

    logger.info("Starting Transcriber backend...")

    try:
        # 1. Initialize database first
        logger.info("Initializing database...")
        db_initializer = get_db_initializer()
        database = await db_initializer.initialize_database()
        logger.info(f"Database ready at: {db_initializer.db_path}")

        # 2. Load ML models
        logger.info("Loading ML models (this may take a minute)...")
        transcription_pipeline = TranscriptionPipeline()
        await transcription_pipeline.initialize()

        # 3. Initialize LLM client
        llm_client = LLMClient()

        # 4. Initialize services with database
        dictation_service = DictationService(transcription_pipeline, llm_client)
        meeting_service = MeetingService(transcription_pipeline, llm_client, database)
        settings_service = SettingsService(database)

        logger.info("Backend ready!")

    except Exception as e:
        logger.error(f"Failed to start backend: {e}", exc_info=True)
        raise RuntimeError(f"Backend startup failed: {str(e)}") from e


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up resources on shutdown"""
    global db_initializer

    logger.info("Shutting down Transcriber backend...")

    if db_initializer:
        try:
            await db_initializer.close()
            logger.info("Database connection closed")
        except Exception as e:
            logger.error(f"Error closing database: {e}")


# === Request/Response Models ===

class TranscribeRequest(BaseModel):
    """Request model for dictation transcription"""
    language: Optional[str] = None  # Auto-detect if None
    enable_ai_editing: bool = False
    context: Optional[str] = None  # Active window name for context-aware editing


class TranscribeResponse(BaseModel):
    """Response model for transcription"""
    text: str
    language: str
    confidence: float
    processing_time_ms: int


class MeetingStartRequest(BaseModel):
    """Request model to start meeting recording"""
    title: Optional[str] = "Untitled Meeting"
    language: Optional[str] = None


class MeetingStartResponse(BaseModel):
    """Response model for meeting start"""
    meeting_id: int
    status: str


class MeetingSegment(BaseModel):
    """Meeting transcript segment"""
    speaker_label: str
    text: str
    start_time: float
    end_time: float
    confidence: float


class MeetingTranscript(BaseModel):
    """Complete meeting transcript"""
    meeting_id: int
    title: str
    duration_seconds: int
    language: str
    segments: List[MeetingSegment]


# === API Endpoints ===

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "service": "Transcriber API",
        "version": "0.1.0"
    }


@app.get("/health")
async def health_check():
    """
    Comprehensive health check endpoint

    Returns:
        Health status including database connection state
    """
    global db_initializer, database

    # Check database health
    db_health = {"status": "unknown", "connected": False}
    if db_initializer:
        db_health = await db_initializer.check_database_health()

    # Check if services are initialized
    services_ready = all([
        transcription_pipeline is not None,
        llm_client is not None,
        dictation_service is not None,
        meeting_service is not None,
        database is not None
    ])

    # Overall status
    overall_status = "healthy" if (db_health.get("status") == "healthy" and services_ready) else "unhealthy"

    return {
        "status": overall_status,
        "service": "Transcriber API",
        "version": "0.1.0",
        "database": db_health,
        "services": {
            "transcription_pipeline": transcription_pipeline is not None,
            "llm_client": llm_client is not None,
            "dictation_service": dictation_service is not None,
            "meeting_service": meeting_service is not None,
            "database": database is not None
        }
    }


# === Dictation Endpoints ===

@app.get("/dictation/microphones")
async def list_microphones():
    """
    List available microphone devices

    Returns:
        List of microphone devices with id, name, and capabilities
    """
    try:
        microphones = dictation_service.list_microphones()
        default_mic = dictation_service.get_default_microphone()

        return {
            "microphones": microphones,
            "default": default_mic
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list microphones: {str(e)}")


@app.post("/dictation/transcribe", response_model=TranscribeResponse)
async def transcribe_dictation(
    audio: UploadFile = File(...),
    language: Optional[str] = None,
    enable_ai_editing: bool = False,
    context: Optional[str] = None
):
    """
    Transcribe audio for hotkey dictation mode

    Args:
        audio: Audio file (WAV, MP3, FLAC, etc.)
        language: Target language code (ar, en, etc.) - auto-detect if None
        enable_ai_editing: Apply AI tone adjustment
        context: Active window name for context-aware editing

    Returns:
        TranscribeResponse with transcribed text
    """
    try:
        audio_data = await audio.read()

        result = await dictation_service.process_audio(
            audio_data=audio_data,
            language=language,
            enable_ai_editing=enable_ai_editing,
            context=context
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")


@app.websocket("/ws/dictation")
async def dictation_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for push-to-talk dictation mode

    Protocol:
        Client -> Server:
            {"action": "start", "device_id": Optional[int]}
            {"action": "stop", "language": Optional[str], "enable_ai_editing": bool, "context": Optional[str]}
            {"action": "cancel"}

        Server -> Client:
            {"type": "status", "message": str, "recording": bool, "duration": float}
            {"type": "result", "text": str, "language": str, "confidence": float, "processing_time_ms": int}
            {"type": "error", "message": str}
    """
    await websocket.accept()
    logger.info("Dictation WebSocket connection established")

    try:
        while True:
            data = await websocket.receive_json()
            action = data.get("action")

            if action == "start":
                try:
                    device_id = data.get("device_id")
                    dictation_service.start_recording(device_id=device_id)

                    await websocket.send_json({
                        "type": "status",
                        "message": "Recording started",
                        "recording": True,
                        "duration": 0.0
                    })

                    logger.info(f"Dictation recording started (device_id: {device_id})")

                except Exception as e:
                    logger.error(f"Failed to start recording: {e}")
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Failed to start recording: {str(e)}"
                    })

            elif action == "stop":
                try:
                    language = data.get("language")
                    enable_ai_editing = data.get("enable_ai_editing", False)
                    context = data.get("context")

                    duration = dictation_service.get_recording_duration()

                    await websocket.send_json({
                        "type": "status",
                        "message": "Processing audio...",
                        "recording": False,
                        "duration": duration
                    })

                    result = await dictation_service.record_and_transcribe(
                        language=language,
                        enable_ai_editing=enable_ai_editing,
                        context=context
                    )

                    await websocket.send_json({
                        "type": "result",
                        **result
                    })

                    logger.info(f"Dictation transcribed: '{result['text'][:50]}...' ({duration:.1f}s)")

                except Exception as e:
                    logger.error(f"Failed to transcribe: {e}")
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Failed to transcribe: {str(e)}"
                    })

            elif action == "cancel":
                try:
                    dictation_service.cancel_recording()

                    await websocket.send_json({
                        "type": "status",
                        "message": "Recording cancelled",
                        "recording": False,
                        "duration": 0.0
                    })

                    logger.info("Dictation recording cancelled")

                except Exception as e:
                    logger.error(f"Failed to cancel recording: {e}")
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Failed to cancel recording: {str(e)}"
                    })

            elif action == "status":
                try:
                    is_recording = dictation_service.is_recording
                    duration = dictation_service.get_recording_duration() if is_recording else 0.0

                    await websocket.send_json({
                        "type": "status",
                        "message": "Recording..." if is_recording else "Idle",
                        "recording": is_recording,
                        "duration": duration
                    })

                except Exception as e:
                    logger.error(f"Failed to get status: {e}")
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Failed to get status: {str(e)}"
                    })

            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown action: {action}"
                })

    except WebSocketDisconnect:
        logger.info("Dictation WebSocket disconnected")
        try:
            if dictation_service.is_recording:
                dictation_service.cancel_recording()
        except:
            pass

    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        try:
            await websocket.send_json({
                "type": "error",
                "message": f"WebSocket error: {str(e)}"
            })
        except:
            pass


# === Meeting Endpoints ===

@app.post("/meeting/start", response_model=MeetingStartResponse)
async def start_meeting(request: MeetingStartRequest):
    """
    Start a new meeting recording session

    Args:
        request: Meeting start parameters

    Returns:
        Meeting ID and status
    """
    try:
        meeting_id = await meeting_service.start_meeting(
            title=request.title,
            language=request.language
        )

        return MeetingStartResponse(
            meeting_id=meeting_id,
            status="recording"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start meeting: {str(e)}")


@app.post("/meeting/{meeting_id}/audio")
async def upload_meeting_audio(meeting_id: int, audio: UploadFile = File(...)):
    """
    Upload audio chunk for ongoing meeting

    Args:
        meeting_id: Active meeting ID
        audio: Audio chunk

    Returns:
        Processing status
    """
    try:
        audio_data = await audio.read()

        await meeting_service.process_audio_chunk(
            meeting_id=meeting_id,
            audio_data=audio_data
        )

        return {"status": "processed"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process audio: {str(e)}")


@app.post("/meeting/{meeting_id}/stop")
async def stop_meeting(meeting_id: int):
    """
    Stop meeting recording and finalize transcript

    Args:
        meeting_id: Active meeting ID

    Returns:
        Final meeting status
    """
    try:
        await meeting_service.stop_meeting(meeting_id)

        return {"status": "completed"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stop meeting: {str(e)}")


@app.get("/meeting/{meeting_id}/transcript", response_model=MeetingTranscript)
async def get_meeting_transcript(meeting_id: int):
    """
    Get complete meeting transcript

    Args:
        meeting_id: Meeting ID

    Returns:
        Complete transcript with speaker diarization
    """
    try:
        transcript = await meeting_service.get_transcript(meeting_id)

        if not transcript:
            raise HTTPException(status_code=404, detail="Meeting not found")

        return transcript

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get transcript: {str(e)}")


@app.get("/meetings")
async def list_meetings(limit: int = 50, offset: int = 0):
    """
    List all meetings

    Args:
        limit: Maximum number of meetings to return
        offset: Pagination offset

    Returns:
        List of meetings
    """
    try:
        meetings = await meeting_service.list_meetings(limit=limit, offset=offset)
        return {"meetings": meetings}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list meetings: {str(e)}")


@app.delete("/meeting/{meeting_id}")
async def delete_meeting(meeting_id: int):
    """
    Delete a meeting and its segments

    Args:
        meeting_id: Meeting ID to delete

    Returns:
        Deletion status
    """
    try:
        # Delete meeting from database (cascades to segments)
        await meeting_service.db.execute(
            "DELETE FROM meetings WHERE id = ?",
            (meeting_id,)
        )
        return {"status": "deleted", "meeting_id": meeting_id}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete meeting: {str(e)}")


# === Online Meeting Recording Endpoints ===

@app.get("/online-meeting/devices")
async def get_loopback_devices():
    """
    Get available system audio loopback devices

    Returns:
        List of loopback devices for recording online meetings
    """
    try:
        from services.online_meeting_service import OnlineMeetingService

        # Initialize online meeting service if not exists (minimal for device listing)
        temp_service = OnlineMeetingService(
            transcription_pipeline,
            None,  # Diarizer not needed for device listing
            database   # Use global database
        )

        devices = temp_service.get_available_devices()

        return {"devices": devices}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get devices: {str(e)}")


@app.post("/online-meeting/start")
async def start_online_meeting(
    device_id: int,
    title: Optional[str] = None,
    language: Optional[str] = None
):
    """
    Start recording online meeting from system audio

    Args:
        device_id: Loopback device ID
        title: Meeting title (optional)
        language: Expected language (auto-detect if None)

    Returns:
        Meeting ID and status
    """
    try:
        from services.online_meeting_service import OnlineMeetingService

        # Initialize online meeting service
        global online_meeting_service
        online_meeting_service = OnlineMeetingService(
            transcription_pipeline,
            None,  # Diarizer will be initialized later
            database,  # Use global database
            manager  # Pass WebSocket manager
        )

        meeting_id = await online_meeting_service.start_recording(
            device_id=device_id,
            title=title,
            language=language
        )

        return {
            "meeting_id": meeting_id,
            "status": "recording"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start recording: {str(e)}")


@app.post("/online-meeting/stop")
async def stop_online_meeting():
    """
    Stop online meeting recording

    Returns:
        Meeting summary with stats
    """
    try:
        summary = await online_meeting_service.stop_recording()

        return {
            "status": "completed",
            **summary
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stop recording: {str(e)}")


@app.post("/online-meeting/auto-record/enable")
async def enable_auto_recording(
    device_id: int,
    threshold_db: float = -40.0,
    silence_timeout: int = 300
):
    """
    Enable automatic meeting detection and recording

    Args:
        device_id: Loopback device ID to monitor
        threshold_db: Audio level threshold in dB (default: -40dB)
        silence_timeout: Silence duration before auto-stop in seconds (default: 300s/5min)

    Returns:
        Monitoring status
    """
    try:
        result = await online_meeting_service.enable_auto_recording(
            device_id=device_id,
            threshold_db=threshold_db,
            silence_timeout_seconds=float(silence_timeout)
        )
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to enable auto-recording: {str(e)}")


@app.post("/online-meeting/auto-record/disable")
async def disable_auto_recording():
    """
    Disable automatic meeting detection

    Returns:
        Status
    """
    try:
        result = await online_meeting_service.disable_auto_recording()
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to disable auto-recording: {str(e)}")


@app.post("/online-meeting/auto-record/calibrate")
async def calibrate_auto_recording(duration: int = 5):
    """
    Auto-calibrate detection threshold based on ambient noise

    Args:
        duration: Calibration duration in seconds (default: 5)

    Returns:
        Calibration result with new threshold
    """
    try:
        result = await online_meeting_service.calibrate_threshold(
            duration_seconds=float(duration)
        )
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to calibrate: {str(e)}")


# === Settings Endpoints ===

@app.get("/settings")
async def get_settings():
    """
    Get all application settings

    Returns:
        Dictionary of all settings with their current values
    """
    try:
        settings = await settings_service.get_all_settings()
        return settings

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get settings: {str(e)}")


@app.post("/settings")
async def update_settings(settings: Dict[str, Any]):
    """
    Update application settings

    Args:
        settings: Dictionary of settings to update

    Returns:
        Updated settings dictionary
    """
    try:
        updated_settings = await settings_service.update_settings(settings)
        return updated_settings

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update settings: {str(e)}")


@app.get("/settings/{key}")
async def get_setting(key: str):
    """
    Get a single setting value

    Args:
        key: Setting key

    Returns:
        Setting value
    """
    try:
        value = await settings_service.get_setting(key)
        return {"key": key, "value": value}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get setting: {str(e)}")


@app.post("/settings/test-llm")
async def test_llm_connection():
    """
    Test LLM connection with current settings

    Returns:
        Test result with status and message
    """
    try:
        result = await settings_service.test_llm_connection()
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to test LLM: {str(e)}")


@app.get("/settings/storage/usage")
async def get_storage_usage():
    """
    Get storage usage statistics

    Returns:
        Storage usage information
    """
    try:
        usage = await settings_service.get_storage_usage()
        return usage

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get storage usage: {str(e)}")


@app.post("/settings/storage/clear")
async def clear_old_recordings(days_old: int = 30):
    """
    Clear recordings older than specified days

    Args:
        days_old: Delete recordings older than this many days (default: 30)

    Returns:
        Deletion summary
    """
    try:
        result = await settings_service.clear_old_recordings(days_old)
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear recordings: {str(e)}")


@app.websocket("/ws/online-meeting/{meeting_id}")
async def online_meeting_websocket(websocket: WebSocket, meeting_id: int):
    """
    WebSocket for real-time transcript updates

    Args:
        meeting_id: Active meeting ID
    """
    await manager.connect(websocket, meeting_id)

    try:
        # Keep connection alive and listen for client messages
        while True:
            # Wait for any message from client (heartbeat, etc.)
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                await websocket.send_json({"type": "ping"})
            except:
                break

    except WebSocketDisconnect:
        manager.disconnect(websocket, meeting_id)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )
