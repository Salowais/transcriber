"""
Transcriber Backend - FastAPI Entry Point

Provides REST API for:
- Hotkey dictation mode
- Meeting transcription mode
- LLM integration (tone adjustment)
- Settings management
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uvicorn

from core.transcription import TranscriptionPipeline
from core.llm_client import LLMClient
from services.dictation_service import DictationService
from services.meeting_service import MeetingService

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


@app.on_event("startup")
async def startup_event():
    """Initialize ML models and services on startup"""
    global transcription_pipeline, llm_client, dictation_service, meeting_service

    print("🚀 Starting Transcriber backend...")
    print("📦 Loading ML models (this may take a minute)...")

    # Initialize transcription pipeline
    transcription_pipeline = TranscriptionPipeline()
    await transcription_pipeline.initialize()

    # Initialize LLM client
    llm_client = LLMClient()

    # Initialize services
    dictation_service = DictationService(transcription_pipeline, llm_client)
    meeting_service = MeetingService(transcription_pipeline, llm_client)

    print("✅ Backend ready!")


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


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )
