# Decision Architecture: Transcriber

## Executive Summary

Transcriber is a free, open-source, Arabic-first voice-to-text transcription tool combining local WhisperX processing, AI tone adjustment via LLM integration, and meeting transcription with speaker diarization. The architecture follows a **local-first, privacy-preserving design** with two primary modes: **hotkey dictation** (quick text injection) and **meeting transcription** (long-form recording with speaker identification).

**Key Architectural Principles:**
1. **Privacy-First:** All audio processing happens locally, no cloud uploads required
2. **Modular LLM:** Support both LM Studio (local) and remote LLM servers (configurable)
3. **Dual-Mode Operation:** Separate pipelines for hotkey dictation vs meeting transcription
4. **Arabic-Native:** RTL text support, Arabic UI, code-switching handling
5. **Extensible:** Plugin architecture for community contributions

**Technology Stack:**
- **Backend:** Python 3.9+ (FastAPI, WhisperX, Pyannote.audio)
- **Frontend:** Electron + React + TypeScript
- **ML Models:** Whisper large-v3 (transcription), Pyannote (diarization)
- **LLM Integration:** LM Studio (local) or Remote API (OpenAI, Anthropic, custom)
- **Storage:** SQLite (local database for history, meetings, dictionary)

---

## Decision Summary

| Category | Decision | Version | Affects Epics | Rationale |
| -------- | -------- | ------- | ------------- | --------- |
| **Desktop Framework** | Electron | Latest | All UI epics | Cross-platform (Windows MVP, macOS/Linux Phase 2), mature ecosystem, easier than Tauri for MVP |
| **UI Framework** | React + TypeScript | React 18+ | All UI epics | Team familiarity, strong ecosystem, TypeScript for safety |
| **Backend Language** | Python 3.9+ | 3.9+ | All backend epics | WhisperX/Pyannote are Python, ML ecosystem, rapid development |
| **API Framework** | FastAPI | 0.100+ | Backend APIs | Async support, WebSocket for streaming, auto-generated docs |
| **Transcription Engine** | WhisperX | Latest | Transcription epics | 70x realtime performance, Arabic support, local processing |
| **Speaker Diarization** | Pyannote.audio | 3.0+ | Meeting epic | State-of-the-art accuracy, integrates with Whisper pipeline |
| **LLM Integration** | LM Studio + Remote API | N/A | AI editing epic | Flexibility: local (privacy) or remote (quality), user choice |
| **Local Database** | SQLite | 3.35+ | Storage epics | Embedded, no server, simple schema, good for local-first |
| **Hotkey Library** | pynput | Latest | Hotkey epic | Cross-platform keyboard hooks, reliable on Windows |
| **Audio Capture** | sounddevice | Latest | Audio epics | Low-latency audio capture, cross-platform |
| **Text Injection** | pyperclip + Win32 API | N/A | Dictation epic | Clipboard fallback + native injection for max compatibility |
| **State Management** | Zustand | Latest | Frontend state | Lightweight, React-friendly, simpler than Redux |
| **Styling** | Tailwind CSS | 3.0+ | UI styling | Utility-first, rapid development, consistent design |
| **IPC Protocol** | Electron IPC + WebSocket | N/A | Frontend-backend | IPC for system control, WebSocket for streaming transcripts |

---

## Project Structure

```
transcriber/
├── backend/                      # Python backend
│   ├── main.py                   # FastAPI entry point
│   ├── api/
│   │   ├── dictation.py          # Hotkey dictation endpoints
│   │   ├── meeting.py            # Meeting transcription endpoints
│   │   ├── llm.py                # LLM integration endpoints
│   │   └── settings.py           # Settings and config endpoints
│   ├── core/
│   │   ├── audio_capture.py      # Audio input handling
│   │   ├── transcription.py      # WhisperX integration
│   │   ├── diarization.py        # Pyannote speaker diarization
│   │   ├── llm_client.py         # LM Studio / Remote LLM client
│   │   ├── text_injection.py     # OS-level text injection
│   │   └── vad.py                # Voice Activity Detection
│   ├── models/
│   │   ├── transcript.py         # Transcript data model
│   │   ├── meeting.py            # Meeting data model
│   │   ├── dictionary.py         # Personal dictionary model
│   │   └── settings.py           # User settings model
│   ├── db/
│   │   ├── database.py           # SQLite connection
│   │   └── migrations/           # Schema migrations
│   ├── services/
│   │   ├── dictation_service.py  # Hotkey mode logic
│   │   ├── meeting_service.py    # Meeting mode logic
│   │   ├── llm_service.py        # AI post-processing
│   │   └── dictionary_service.py # Personal dictionary management
│   └── utils/
│       ├── arabic.py             # Arabic text processing (RTL, diacritics)
│       ├── language_detect.py    # Language detection
│       └── logger.py             # Logging configuration
├── frontend/                     # Electron + React frontend
│   ├── electron/
│   │   ├── main.ts               # Electron main process
│   │   ├── preload.ts            # Preload script (IPC bridge)
│   │   └── tray.ts               # System tray management
│   ├── src/
│   │   ├── App.tsx               # Root component
│   │   ├── components/
│   │   │   ├── SystemTray/       # Tray icon component
│   │   │   ├── Settings/         # Settings panel
│   │   │   ├── MeetingViewer/    # Meeting transcript viewer
│   │   │   ├── History/          # Transcription history
│   │   │   ├── Dictionary/       # Personal dictionary editor
│   │   │   └── Onboarding/       # Tutorial flow
│   │   ├── pages/
│   │   │   ├── Home.tsx          # Main dashboard
│   │   │   ├── Meetings.tsx      # Meeting list and viewer
│   │   │   └── Settings.tsx      # Settings page
│   │   ├── hooks/
│   │   │   ├── useTranscription.ts  # Transcription state
│   │   │   ├── useMeeting.ts        # Meeting state
│   │   │   └── useSettings.ts       # Settings state
│   │   ├── stores/
│   │   │   ├── transcriptionStore.ts # Zustand store
│   │   │   ├── meetingStore.ts      # Meeting store
│   │   │   └── settingsStore.ts     # Settings store
│   │   ├── services/
│   │   │   ├── api.ts            # Backend API client
│   │   │   └── websocket.ts      # WebSocket client
│   │   ├── i18n/
│   │   │   ├── ar.json           # Arabic translations
│   │   │   └── en.json           # English translations
│   │   └── utils/
│   │       └── rtl.ts            # RTL text utilities
│   └── public/
│       └── assets/               # Icons, images
├── models/                       # ML models (downloaded on first run)
│   ├── whisper-large-v3/         # Whisper model
│   └── pyannote-diarization/     # Diarization model
├── docs/
│   ├── product-brief-*.md        # Product brief
│   ├── architecture.md           # This file
│   ├── API.md                    # API documentation
│   └── CONTRIBUTING.md           # Contribution guide
├── tests/
│   ├── backend/                  # Python tests
│   └── frontend/                 # React tests
├── scripts/
│   ├── download_models.py        # Model download script
│   └── setup_dev.sh              # Development setup
├── .github/
│   └── workflows/
│       ├── ci.yml                # CI pipeline
│       └── release.yml           # Release automation
├── package.json                  # Electron + frontend deps
├── requirements.txt              # Python dependencies
├── pyproject.toml                # Python project config
└── README.md                     # Project README
```

---

## Epic to Architecture Mapping

| Epic | Architecture Components | Key Technologies |
|------|------------------------|------------------|
| **Hotkey Dictation** | `dictation_service.py`, `audio_capture.py`, `transcription.py`, `text_injection.py`, hotkey hooks | pynput, WhisperX, Win32 API |
| **Meeting Transcription** | `meeting_service.py`, `diarization.py`, `vad.py`, `MeetingViewer` component, SQLite storage | Pyannote.audio, VAD, React |
| **AI Tone Adjustment** | `llm_service.py`, `llm_client.py`, LM Studio integration, remote API support | LangChain, OpenAI SDK |
| **Arabic Support** | `arabic.py` utils, RTL components, Arabic UI translations, Whisper Arabic model | React RTL, i18next |
| **Personal Dictionary** | `dictionary_service.py`, `Dictionary` component, SQLite storage, auto-learning | SQLite FTS5 |
| **Settings & Config** | `settings.py` models, `Settings` component, config persistence | JSON config file |
| **Transcription History** | `History` component, SQLite queries, search functionality | SQLite FTS5, React |
| **System Tray UI** | `tray.ts`, Electron tray API, visual status indicators | Electron |
| **LLM Integration** | `llm_client.py`, LM Studio SDK, OpenAI/Anthropic clients | OpenAI SDK, HTTP |
| **Export Functionality** | Export service, markdown/PDF generators | markdown-pdf |

---

## Technology Stack Details

### Core Technologies

**Backend Stack:**
```python
# requirements.txt (key dependencies)
fastapi==0.104.1          # API framework
uvicorn[standard]==0.24.0 # ASGI server
websockets==12.0          # WebSocket support
faster-whisper==0.10.0    # WhisperX (optimized Whisper)
pyannote.audio==3.1.0     # Speaker diarization
torch==2.1.0              # PyTorch for ML
sounddevice==0.4.6        # Audio capture
pynput==1.7.6             # Hotkey detection
pyperclip==1.8.2          # Clipboard operations
pywin32==306              # Windows API (text injection)
sqlalchemy==2.0.23        # ORM for SQLite
openai==1.3.5             # OpenAI API client
anthropic==0.7.0          # Anthropic API client
langchain==0.1.0          # LLM orchestration
pydantic==2.5.0           # Data validation
```

**Frontend Stack:**
```json
// package.json (key dependencies)
{
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "electron": "^27.0.0",
    "typescript": "^5.2.2",
    "zustand": "^4.4.6",
    "axios": "^1.6.2",
    "i18next": "^23.7.0",
    "react-i18next": "^13.5.0",
    "tailwindcss": "^3.3.5",
    "recharts": "^2.10.0",
    "react-markdown": "^9.0.1",
    "lucide-react": "^0.294.0"
  },
  "devDependencies": {
    "vite": "^5.0.0",
    "electron-builder": "^24.6.4",
    "@types/react": "^18.2.42",
    "eslint": "^8.54.0",
    "prettier": "^3.1.0"
  }
}
```

**ML Models:**
- **Whisper large-v3:** 3GB, supports Arabic + 100 languages
- **Pyannote diarization-3.0:** 500MB, speaker identification
- Total model size: ~3.5GB (one-time download)

### Integration Points

**1. Frontend ↔ Backend Communication:**
```typescript
// IPC for system operations
ipcRenderer.invoke('start-dictation')
ipcRenderer.invoke('stop-dictation')
ipcRenderer.invoke('get-settings')

// WebSocket for real-time transcription
const ws = new WebSocket('ws://localhost:8000/ws/transcribe')
ws.onmessage = (event) => {
  const { text, is_final } = JSON.parse(event.data)
  // Update UI with partial/final transcripts
}
```

**2. LLM Integration:**
```python
# llm_client.py - Abstraction layer
class LLMClient:
    def __init__(self, config):
        if config.llm_type == "lm_studio":
            self.client = LMStudioClient(config.lm_studio_url)
        elif config.llm_type == "openai":
            self.client = OpenAI(api_key=config.openai_key)
        elif config.llm_type == "anthropic":
            self.client = Anthropic(api_key=config.anthropic_key)

    async def adjust_tone(self, text: str, context: str) -> str:
        # Tone adjustment logic
        pass
```

**3. Audio Pipeline:**
```
Microphone → sounddevice → Audio Buffer → WhisperX → Transcript
                                ↓
                          VAD (silence detection)
                                ↓
                    Pyannote (speaker diarization) ← Meeting Mode
```

**4. Text Injection:**
```python
# Windows: Win32 API for direct injection
# Fallback: Clipboard + Ctrl+V simulation
def inject_text(text: str, method: str = "auto"):
    if method == "win32":
        # Use SendInput API for direct injection
        win32api.SendMessage(hwnd, WM_SETTEXT, 0, text)
    else:
        # Clipboard fallback
        pyperclip.copy(text)
        keyboard.press_and_release('ctrl+v')
```

---

## Implementation Patterns

### 1. Dual-Mode Architecture Pattern

**Pattern:** Separate service classes for dictation vs meeting mode, shared audio/transcription pipeline

```python
# Shared pipeline
class TranscriptionPipeline:
    def __init__(self, whisper_model, llm_client):
        self.whisper = whisper_model
        self.llm = llm_client

    async def transcribe(self, audio_chunk: bytes, language: str = "auto"):
        # WhisperX transcription
        result = await self.whisper.transcribe(audio_chunk, language)
        return result

# Dictation mode (fast, real-time)
class DictationService:
    def __init__(self, pipeline: TranscriptionPipeline):
        self.pipeline = pipeline
        self.mode = "realtime"

    async def process_hotkey_audio(self, audio: bytes):
        # 1. Transcribe
        transcript = await self.pipeline.transcribe(audio)

        # 2. AI tone adjustment (optional)
        if settings.ai_editing_enabled:
            transcript = await self.llm.adjust_tone(
                transcript,
                context=get_active_window_name()
            )

        # 3. Inject text
        inject_text(transcript)

# Meeting mode (accurate, long-form)
class MeetingService:
    def __init__(self, pipeline: TranscriptionPipeline, diarizer):
        self.pipeline = pipeline
        self.diarizer = diarizer
        self.mode = "meeting"

    async def process_meeting_audio(self, audio_stream):
        # 1. VAD segmentation
        segments = self.vad.segment(audio_stream)

        # 2. Speaker diarization
        speaker_labels = await self.diarizer.identify_speakers(audio_stream)

        # 3. Transcribe each segment
        transcripts = []
        for segment, speaker in zip(segments, speaker_labels):
            text = await self.pipeline.transcribe(segment.audio)
            transcripts.append({
                "speaker": speaker,
                "timestamp": segment.start_time,
                "text": text
            })

        # 4. Save to database
        await db.save_meeting(transcripts)
```

### 2. LLM Abstraction Pattern

**Pattern:** Single interface for multiple LLM backends (local + cloud)

```python
from abc import ABC, abstractmethod

class BaseLLMProvider(ABC):
    @abstractmethod
    async def complete(self, prompt: str, **kwargs) -> str:
        pass

class LMStudioProvider(BaseLLMProvider):
    def __init__(self, base_url: str = "http://localhost:1234/v1"):
        self.client = OpenAI(base_url=base_url, api_key="not-needed")

    async def complete(self, prompt: str, **kwargs) -> str:
        response = await self.client.chat.completions.create(
            model="local-model",
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        return response.choices[0].message.content

class RemoteLLMProvider(BaseLLMProvider):
    def __init__(self, api_key: str, provider: str):
        if provider == "openai":
            self.client = OpenAI(api_key=api_key)
        elif provider == "anthropic":
            self.client = Anthropic(api_key=api_key)

    async def complete(self, prompt: str, **kwargs) -> str:
        # Provider-specific logic
        pass

# Factory
def create_llm_provider(config: LLMConfig) -> BaseLLMProvider:
    if config.type == "lm_studio":
        return LMStudioProvider(config.base_url)
    elif config.type == "openai":
        return RemoteLLMProvider(config.api_key, "openai")
    elif config.type == "anthropic":
        return RemoteLLMProvider(config.api_key, "anthropic")
    else:
        raise ValueError(f"Unknown LLM type: {config.type}")
```

### 3. Arabic Text Handling Pattern

**Pattern:** Utility functions for RTL, diacritics, code-switching

```python
# backend/utils/arabic.py
import re
from typing import Tuple

def is_arabic_text(text: str) -> bool:
    """Check if text contains Arabic characters"""
    arabic_pattern = re.compile(r'[\u0600-\u06FF]')
    return bool(arabic_pattern.search(text))

def detect_text_direction(text: str) -> str:
    """Detect if text is RTL or LTR"""
    arabic_count = len(re.findall(r'[\u0600-\u06FF]', text))
    latin_count = len(re.findall(r'[a-zA-Z]', text))

    if arabic_count > latin_count:
        return "rtl"
    else:
        return "ltr"

def handle_code_switching(text: str) -> Tuple[str, List[str]]:
    """
    Handle Arabic-English code-switching
    Returns processed text and list of languages detected
    """
    # Segment text by language
    segments = []
    current_lang = None
    current_text = ""

    for char in text:
        if '\u0600' <= char <= '\u06FF':
            lang = "ar"
        elif 'a' <= char.lower() <= 'z':
            lang = "en"
        else:
            lang = current_lang or "neutral"

        if lang != current_lang and current_text:
            segments.append((current_lang, current_text))
            current_text = char
            current_lang = lang
        else:
            current_text += char

    if current_text:
        segments.append((current_lang, current_text))

    languages = list(set(lang for lang, _ in segments if lang != "neutral"))
    return text, languages

# Frontend RTL handling
// src/utils/rtl.ts
export const getTextDirection = (text: string): 'rtl' | 'ltr' => {
  const arabicPattern = /[\u0600-\u06FF]/
  const hasArabic = arabicPattern.test(text)
  const hasLatin = /[a-zA-Z]/.test(text)

  if (hasArabic && !hasLatin) return 'rtl'
  if (hasLatin && !hasArabic) return 'ltr'

  // Code-switching: count characters
  const arabicChars = (text.match(/[\u0600-\u06FF]/g) || []).length
  const latinChars = (text.match(/[a-zA-Z]/g) || []).length

  return arabicChars > latinChars ? 'rtl' : 'ltr'
}

export const applyRTL = (element: HTMLElement, text: string) => {
  element.dir = getTextDirection(text)
}
```

### 4. Plugin Architecture Pattern

**Pattern:** Event-driven plugin system for extensibility

```python
# backend/core/plugin_system.py
from typing import Callable, Dict, List

class PluginSystem:
    def __init__(self):
        self.hooks: Dict[str, List[Callable]] = {}

    def register_hook(self, event_name: str, callback: Callable):
        """Register a plugin hook"""
        if event_name not in self.hooks:
            self.hooks[event_name] = []
        self.hooks[event_name].append(callback)

    async def trigger_hook(self, event_name: str, **kwargs):
        """Trigger all hooks for an event"""
        if event_name not in self.hooks:
            return

        for callback in self.hooks[event_name]:
            await callback(**kwargs)

# Usage example
plugins = PluginSystem()

# Plugin: Custom dictionary enhancement
@plugins.register_hook("post_transcribe")
async def enhance_with_custom_dict(transcript: str, **kwargs):
    # Apply custom dictionary replacements
    return enhanced_transcript

# Plugin: Export to Notion
@plugins.register_hook("meeting_complete")
async def export_to_notion(meeting_id: int, **kwargs):
    # Export meeting to Notion database
    pass
```

---

## Consistency Rules

### Naming Conventions

**Python (Backend):**
```python
# Files: snake_case
dictation_service.py
meeting_service.py

# Classes: PascalCase
class TranscriptionPipeline:
    pass

class MeetingService:
    pass

# Functions/methods: snake_case
def process_audio_chunk(audio: bytes):
    pass

async def get_transcript_by_id(transcript_id: int):
    pass

# Constants: UPPER_SNAKE_CASE
MAX_RECORDING_DURATION = 3600  # 1 hour
DEFAULT_LANGUAGE = "ar"

# Private methods: _leading_underscore
def _internal_helper():
    pass
```

**TypeScript (Frontend):**
```typescript
// Files: PascalCase for components, camelCase for utilities
MeetingViewer.tsx
transcriptionService.ts

// Components: PascalCase
const MeetingViewer: React.FC = () => { }

// Functions: camelCase
const formatTimestamp = (seconds: number) => { }

// Interfaces: PascalCase with I prefix (optional)
interface TranscriptionState {
  text: string
  isFinal: boolean
}

// Constants: UPPER_SNAKE_CASE
const MAX_HISTORY_ITEMS = 100

// Hooks: use prefix
const useTranscription = () => { }
```

**Database:**
```sql
-- Tables: snake_case, plural
CREATE TABLE transcriptions (...)
CREATE TABLE meetings (...)
CREATE TABLE personal_dictionary (...)

-- Columns: snake_case
id, created_at, transcript_text, speaker_label
```

### Code Organization

**Feature-based structure:**
```
# Backend: Organize by domain/feature
backend/
  services/     # Business logic
  models/       # Data models
  api/          # API endpoints
  core/         # Core utilities (audio, transcription, etc.)
  db/           # Database layer

# Frontend: Component-based
frontend/src/
  components/   # Reusable UI components
  pages/        # Page-level components
  hooks/        # Custom React hooks
  stores/       # State management
  services/     # API clients
```

**Separation of concerns:**
- **Services:** Business logic, no direct API exposure
- **API routes:** Thin layer, delegates to services
- **Models:** Data validation and serialization only
- **Components:** UI rendering, no business logic

### Error Handling

**Backend:**
```python
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

class TranscriptionError(Exception):
    """Base exception for transcription errors"""
    pass

class ModelNotLoadedError(TranscriptionError):
    """Raised when ML model is not loaded"""
    pass

class AudioCaptureError(TranscriptionError):
    """Raised when audio capture fails"""
    pass

# API layer: Convert to HTTP errors
@app.post("/api/transcribe")
async def transcribe(audio: bytes):
    try:
        result = await transcription_service.transcribe(audio)
        return {"text": result}
    except ModelNotLoadedError as e:
        logger.error(f"Model not loaded: {e}")
        raise HTTPException(status_code=503, detail="Transcription model not ready")
    except AudioCaptureError as e:
        logger.error(f"Audio capture failed: {e}")
        raise HTTPException(status_code=400, detail="Invalid audio data")
    except Exception as e:
        logger.exception("Unexpected error during transcription")
        raise HTTPException(status_code=500, detail="Internal server error")

# Service layer: Raise domain exceptions
class TranscriptionService:
    async def transcribe(self, audio: bytes) -> str:
        if not self.model_loaded:
            raise ModelNotLoadedError("Whisper model not initialized")

        try:
            result = await self.whisper.transcribe(audio)
            return result
        except Exception as e:
            raise TranscriptionError(f"Transcription failed: {str(e)}")
```

**Frontend:**
```typescript
// Error boundary for React components
class ErrorBoundary extends React.Component {
  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error('Component error:', error, errorInfo)
    // Log to error tracking service
  }
}

// API error handling
const transcriptionService = {
  async startDictation(): Promise<void> {
    try {
      const response = await api.post('/api/dictation/start')
      return response.data
    } catch (error) {
      if (axios.isAxiosError(error)) {
        if (error.response?.status === 503) {
          throw new Error('Transcription service is not ready. Please wait.')
        } else if (error.response?.status === 400) {
          throw new Error('Invalid request. Please check your microphone.')
        }
      }
      throw new Error('Unexpected error occurred')
    }
  }
}

// User-friendly error display
const handleError = (error: Error) => {
  toast.error(error.message, {
    duration: 5000,
    position: 'top-right'
  })
}
```

### Logging Strategy

**Structured logging with context:**
```python
import logging
import json
from datetime import datetime

# Configure structured JSON logging
class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_obj = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }

        if hasattr(record, 'extra'):
            log_obj.update(record.extra)

        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_obj)

# Usage
logger = logging.getLogger(__name__)

logger.info("Transcription started", extra={
    "language": "ar",
    "mode": "dictation",
    "model": "whisper-large-v3"
})

logger.error("Transcription failed", extra={
    "error_type": "ModelNotLoadedError",
    "user_id": user.id
})

# Performance logging
@contextmanager
def log_performance(operation: str):
    start = time.time()
    try:
        yield
    finally:
        duration = time.time() - start
        logger.info(f"{operation} completed", extra={
            "operation": operation,
            "duration_ms": duration * 1000
        })

# Usage
with log_performance("transcribe_audio"):
    result = await transcribe(audio)
```

**Log levels:**
- **DEBUG:** Detailed diagnostic info (model loading, audio chunks)
- **INFO:** General operational events (transcription started/completed)
- **WARNING:** Recoverable issues (slow transcription, fallback to clipboard)
- **ERROR:** Error events that need attention (model load failure, API errors)
- **CRITICAL:** System-level failures (database corruption, critical service down)

---

## Data Architecture

### SQLite Schema

```sql
-- Transcription history (hotkey dictation)
CREATE TABLE transcriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    language VARCHAR(10) NOT NULL,  -- 'ar', 'en', 'mixed'
    mode VARCHAR(20) DEFAULT 'dictation',  -- 'dictation' or 'meeting'
    app_context VARCHAR(255),  -- Active window/app name
    duration_ms INTEGER,  -- Recording duration
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Full-text search
    FOREIGN KEY (id) REFERENCES transcriptions_fts(rowid)
);

-- Full-text search index
CREATE VIRTUAL TABLE transcriptions_fts USING fts5(
    text,
    content='transcriptions',
    content_rowid='id'
);

-- Meetings (long-form transcriptions)
CREATE TABLE meetings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(255),
    duration_seconds INTEGER,
    language VARCHAR(10),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    audio_file_path TEXT,  -- Optional: path to audio file

    -- Metadata
    participant_count INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'active'  -- 'active', 'completed', 'archived'
);

-- Meeting segments (speaker turns)
CREATE TABLE meeting_segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id INTEGER NOT NULL,
    speaker_label VARCHAR(50) NOT NULL,  -- 'Speaker 1', 'Speaker 2', etc.
    text TEXT NOT NULL,
    start_time REAL NOT NULL,  -- Seconds from meeting start
    end_time REAL NOT NULL,
    confidence REAL,  -- Transcription confidence score

    FOREIGN KEY (meeting_id) REFERENCES meetings(id) ON DELETE CASCADE
);

CREATE INDEX idx_meeting_segments_meeting_id ON meeting_segments(meeting_id);
CREATE INDEX idx_meeting_segments_time ON meeting_segments(start_time);

-- Personal dictionary
CREATE TABLE personal_dictionary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    term VARCHAR(255) NOT NULL UNIQUE,
    replacement TEXT NOT NULL,
    language VARCHAR(10),
    frequency INTEGER DEFAULT 1,  -- Usage count
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_dictionary_term ON personal_dictionary(term);
CREATE INDEX idx_dictionary_language ON personal_dictionary(language);

-- User settings
CREATE TABLE settings (
    key VARCHAR(100) PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Example settings entries
INSERT INTO settings (key, value) VALUES
    ('hotkey', '{"ctrl": true, "shift": true, "key": "space"}'),
    ('default_language', 'ar'),
    ('llm_provider', 'lm_studio'),
    ('llm_url', 'http://localhost:1234/v1'),
    ('ai_editing_enabled', 'true'),
    ('theme', 'dark');

-- Annotations (meeting highlights)
CREATE TABLE meeting_annotations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id INTEGER NOT NULL,
    segment_id INTEGER,  -- Optional: link to specific segment
    annotation_type VARCHAR(50),  -- 'highlight', 'action_item', 'note'
    text TEXT,
    timestamp REAL,  -- Position in meeting
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (meeting_id) REFERENCES meetings(id) ON DELETE CASCADE,
    FOREIGN KEY (segment_id) REFERENCES meeting_segments(id) ON DELETE SET NULL
);
```

### Data Models (Python)

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List

class TranscriptionCreate(BaseModel):
    text: str
    language: str
    mode: str = "dictation"
    app_context: Optional[str] = None
    duration_ms: Optional[int] = None

class Transcription(TranscriptionCreate):
    id: int
    created_at: datetime

class MeetingCreate(BaseModel):
    title: Optional[str] = "Untitled Meeting"
    language: str = "ar"

class Meeting(MeetingCreate):
    id: int
    duration_seconds: int = 0
    participant_count: int = 0
    status: str = "active"
    created_at: datetime
    updated_at: datetime
    segments: List['MeetingSegment'] = []

class MeetingSegment(BaseModel):
    id: int
    meeting_id: int
    speaker_label: str
    text: str
    start_time: float
    end_time: float
    confidence: Optional[float] = None

class DictionaryEntry(BaseModel):
    id: Optional[int] = None
    term: str
    replacement: str
    language: str
    frequency: int = 1
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class Settings(BaseModel):
    hotkey: dict
    default_language: str = "ar"
    llm_provider: str = "lm_studio"
    llm_url: str = "http://localhost:1234/v1"
    ai_editing_enabled: bool = True
    theme: str = "dark"
```

---

## API Contracts

### REST API Endpoints

**Dictation API:**
```
POST   /api/dictation/start
POST   /api/dictation/stop
GET    /api/dictation/status
DELETE /api/dictation/cancel
```

**Meeting API:**
```
POST   /api/meetings                  # Create new meeting
GET    /api/meetings                  # List meetings
GET    /api/meetings/{id}             # Get meeting details
PUT    /api/meetings/{id}             # Update meeting
DELETE /api/meetings/{id}             # Delete meeting
POST   /api/meetings/{id}/start       # Start recording
POST   /api/meetings/{id}/stop        # Stop recording
GET    /api/meetings/{id}/export      # Export (markdown/PDF)
POST   /api/meetings/{id}/annotate    # Add annotation
```

**LLM API:**
```
POST   /api/llm/adjust-tone           # Adjust text tone
POST   /api/llm/test-connection       # Test LLM connectivity
GET    /api/llm/config                # Get LLM configuration
PUT    /api/llm/config                # Update LLM configuration
```

**Dictionary API:**
```
GET    /api/dictionary                # List entries
POST   /api/dictionary                # Add entry
PUT    /api/dictionary/{id}           # Update entry
DELETE /api/dictionary/{id}           # Delete entry
POST   /api/dictionary/import         # Bulk import
GET    /api/dictionary/export         # Export as JSON/CSV
```

**Settings API:**
```
GET    /api/settings                  # Get all settings
PUT    /api/settings                  # Update settings
GET    /api/settings/{key}            # Get specific setting
PUT    /api/settings/{key}            # Update specific setting
```

### WebSocket API

**Transcription Stream:**
```javascript
// Connect
const ws = new WebSocket('ws://localhost:8000/ws/transcribe')

// Send audio chunks
ws.send(audioChunk)  // Binary audio data

// Receive transcripts
ws.onmessage = (event) => {
  const data = JSON.parse(event.data)
  /*
  {
    "type": "transcript",
    "text": "مرحبا بك في التطبيق",
    "is_final": false,
    "language": "ar",
    "confidence": 0.95,
    "timestamp": 1234567890
  }
  */
}

// Close connection
ws.close()
```

**Meeting Stream:**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/meeting/{meeting_id}')

ws.onmessage = (event) => {
  const data = JSON.parse(event.data)
  /*
  {
    "type": "segment",
    "speaker": "Speaker 1",
    "text": "This is what I said",
    "start_time": 12.5,
    "end_time": 15.3,
    "confidence": 0.92
  }
  */
}
```

### API Response Format

**Success:**
```json
{
  "success": true,
  "data": { /* ... */ },
  "message": "Operation completed successfully"
}
```

**Error:**
```json
{
  "success": false,
  "error": {
    "code": "MODEL_NOT_LOADED",
    "message": "Transcription model is not ready",
    "details": {}
  }
}
```

---

## Security Architecture

**1. Local-First Privacy:**
- All audio processing happens locally (no cloud uploads)
- Transcripts stored in local SQLite database
- User data never leaves the device (unless LLM is remote)

**2. LLM API Key Security:**
```python
# Encrypt API keys at rest
from cryptography.fernet import Fernet
import keyring  # OS keychain integration

class SecureSettings:
    def __init__(self):
        # Generate or retrieve encryption key from OS keychain
        self.key = self._get_or_create_key()
        self.cipher = Fernet(self.key)

    def _get_or_create_key(self) -> bytes:
        key = keyring.get_password("transcriber", "encryption_key")
        if not key:
            key = Fernet.generate_key()
            keyring.set_password("transcriber", "encryption_key", key.decode())
        return key.encode()

    def encrypt_api_key(self, api_key: str) -> str:
        return self.cipher.encrypt(api_key.encode()).decode()

    def decrypt_api_key(self, encrypted_key: str) -> str:
        return self.cipher.decrypt(encrypted_key.encode()).decode()
```

**3. Input Validation:**
```python
from pydantic import BaseModel, validator

class TranscriptionRequest(BaseModel):
    audio: bytes
    language: str = "ar"

    @validator('audio')
    def validate_audio_size(cls, v):
        max_size = 10 * 1024 * 1024  # 10MB
        if len(v) > max_size:
            raise ValueError(f"Audio too large (max {max_size} bytes)")
        return v

    @validator('language')
    def validate_language(cls, v):
        allowed = ['ar', 'en', 'es', 'fr', 'de', 'zh', 'auto']
        if v not in allowed:
            raise ValueError(f"Language must be one of {allowed}")
        return v
```

**4. Rate Limiting:**
```python
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter

@app.post("/api/transcribe", dependencies=[Depends(RateLimiter(times=60, seconds=60))])
async def transcribe(audio: bytes):
    # Max 60 requests per minute
    pass
```

**5. CORS Configuration:**
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Electron frontend only
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)
```

---

## Performance Considerations

**1. Model Loading Strategy:**
```python
class ModelManager:
    """Lazy-load models on first use, cache in memory"""

    def __init__(self):
        self._whisper_model = None
        self._diarization_model = None

    @property
    def whisper(self):
        if self._whisper_model is None:
            logger.info("Loading Whisper model (this may take 10-30 seconds)...")
            self._whisper_model = load_whisper_model("large-v3")
        return self._whisper_model

    @property
    def diarization(self):
        if self._diarization_model is None:
            logger.info("Loading diarization model...")
            self._diarization_model = load_diarization_model()
        return self._diarization_model

# Global singleton
models = ModelManager()
```

**2. Audio Buffering:**
```python
import asyncio
from collections import deque

class AudioBuffer:
    """Ring buffer for audio chunks with overflow protection"""

    def __init__(self, max_size: int = 100):
        self.buffer = deque(maxlen=max_size)
        self.lock = asyncio.Lock()

    async def add(self, chunk: bytes):
        async with self.lock:
            self.buffer.append(chunk)

    async def get_all(self) -> bytes:
        async with self.lock:
            audio = b''.join(self.buffer)
            self.buffer.clear()
            return audio
```

**3. Transcription Caching:**
```python
from functools import lru_cache
import hashlib

@lru_cache(maxsize=1000)
def get_cached_transcript(audio_hash: str) -> Optional[str]:
    """Cache recent transcriptions to avoid re-processing identical audio"""
    return db.get_transcript_by_hash(audio_hash)

async def transcribe_with_cache(audio: bytes) -> str:
    audio_hash = hashlib.sha256(audio).hexdigest()

    # Check cache
    cached = get_cached_transcript(audio_hash)
    if cached:
        logger.info("Cache hit for audio")
        return cached

    # Transcribe and cache
    transcript = await whisper.transcribe(audio)
    db.save_transcript(audio_hash, transcript)
    return transcript
```

**4. Database Indexing:**
```sql
-- Optimize common queries
CREATE INDEX idx_transcriptions_created_at ON transcriptions(created_at DESC);
CREATE INDEX idx_transcriptions_language ON transcriptions(language);
CREATE INDEX idx_meetings_status_created ON meetings(status, created_at DESC);
CREATE INDEX idx_meeting_segments_meeting_speaker ON meeting_segments(meeting_id, speaker_label);
```

**5. Frontend Optimization:**
```typescript
// Virtual scrolling for long meeting transcripts
import { FixedSizeList } from 'react-window'

const MeetingSegmentList = ({ segments }) => {
  const Row = ({ index, style }) => (
    <div style={style}>
      <Segment data={segments[index]} />
    </div>
  )

  return (
    <FixedSizeList
      height={600}
      itemCount={segments.length}
      itemSize={80}
      width="100%"
    >
      {Row}
    </FixedSizeList>
  )
}

// Debounce search input
import { useDebouncedCallback } from 'use-debounce'

const SearchBar = () => {
  const debouncedSearch = useDebouncedCallback(
    (query) => searchTranscripts(query),
    300  // 300ms delay
  )

  return <input onChange={(e) => debouncedSearch(e.target.value)} />
}
```

**Performance Targets:**
- Hotkey → text injection: <200ms P95
- Meeting transcription: <2x realtime (1 hour meeting = <30 min processing)
- Speaker diarization accuracy: >90%
- UI responsiveness: 60 FPS, <100ms input lag
- Memory usage: <1GB with models loaded
- Startup time: <5 seconds (cold start)

---

## Deployment Architecture

**Development Environment:**
```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
python scripts/download_models.py  # Download Whisper + Pyannote
uvicorn main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev  # Starts Electron in dev mode
```

**Production Build:**
```bash
# Build Electron app
npm run build        # Build React app
npm run package      # Package Electron app

# Output: dist/Transcriber-Setup-1.0.0.exe (Windows)
#         dist/Transcriber-1.0.0.dmg (macOS)
#         dist/Transcriber-1.0.0.AppImage (Linux)
```

**Distribution:**
```yaml
# .github/workflows/release.yml
name: Build and Release
on:
  push:
    tags:
      - 'v*'

jobs:
  build:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [windows-latest, macos-latest, ubuntu-latest]

    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      - uses: actions/setup-node@v3
        with:
          node-version: '18'

      - name: Install dependencies
        run: |
          cd backend && pip install -r requirements.txt
          cd ../frontend && npm install

      - name: Build
        run: |
          cd frontend
          npm run build
          npm run package

      - name: Upload artifacts
        uses: actions/upload-artifact@v3
        with:
          name: transcriber-${{ matrix.os }}
          path: frontend/dist/*

      - name: Create Release
        uses: softprops/action-gh-release@v1
        with:
          files: frontend/dist/*
```

**Auto-Update:**
```typescript
// Electron auto-updater
import { autoUpdater } from 'electron-updater'

autoUpdater.setFeedURL({
  provider: 'github',
  owner: 'your-org',
  repo: 'transcriber'
})

autoUpdater.checkForUpdatesAndNotify()

autoUpdater.on('update-available', () => {
  dialog.showMessageBox({
    type: 'info',
    title: 'Update Available',
    message: 'A new version is available. Download now?',
    buttons: ['Yes', 'Later']
  })
})
```

---

## Development Environment

### Prerequisites

**System Requirements:**
- **OS:** Windows 10/11 (64-bit) - MVP target
- **RAM:** 8GB minimum, 16GB recommended
- **Disk:** 10GB free (models + cache)
- **CPU:** Multi-core processor (Intel i5+, AMD Ryzen 5+)
- **GPU:** Optional (CUDA for faster transcription)

**Software:**
- **Python:** 3.9+ ([Download](https://python.org))
- **Node.js:** 18+ LTS ([Download](https://nodejs.org))
- **Git:** Latest ([Download](https://git-scm.com))
- **LM Studio:** (Optional) For local LLM development ([Download](https://lmstudio.ai))

### Setup Commands

```bash
# 1. Clone repository
git clone https://github.com/your-org/transcriber.git
cd transcriber

# 2. Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Download ML models (one-time, ~3.5GB)
python scripts/download_models.py

# 3. Frontend setup
cd ../frontend
npm install

# 4. Start development servers
# Terminal 1: Backend
cd backend
uvicorn main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
npm run dev  # Opens Electron app

# 5. (Optional) Start LM Studio
# Download and run LM Studio
# Load a model (e.g., Llama 3.1 8B)
# Start local server on http://localhost:1234

# 6. Run tests
cd backend && pytest
cd frontend && npm test
```

**Environment Variables:**
```bash
# .env (backend)
WHISPER_MODEL_SIZE=large-v3
LOG_LEVEL=INFO
DATABASE_URL=sqlite:///./transcriber.db
CORS_ORIGINS=http://localhost:3000

# LLM settings (optional)
LM_STUDIO_URL=http://localhost:1234/v1
OPENAI_API_KEY=sk-xxx  # If using remote LLM
ANTHROPIC_API_KEY=sk-ant-xxx
```

---

## Architecture Decision Records (ADRs)

### ADR-001: Local-First Architecture

**Status:** Accepted
**Date:** 2025-11-01
**Decision:** All audio processing and transcription will happen locally on the user's device, not in the cloud.

**Context:**
- Users are concerned about privacy (audio contains sensitive information)
- Cloud transcription requires internet and adds latency
- Commercial tools (Wispr Flow, Otter.ai) use cloud, leaving a gap for privacy-focused tool

**Consequences:**
- ✅ Pro: Complete privacy, works offline, no cloud costs
- ✅ Pro: Lower latency (no network round-trip)
- ✅ Pro: Unique selling point vs competitors
- ❌ Con: Requires local compute resources (CPU/GPU)
- ❌ Con: Model download size (~3.5GB)
- ❌ Con: Performance varies by user's hardware

**Alternatives Considered:**
- Hybrid (transcription cloud, editing local): Rejected due to privacy concerns
- Pure cloud: Rejected due to privacy and latency

---

### ADR-002: LLM Integration Strategy

**Status:** Accepted
**Date:** 2025-11-01
**Decision:** Support both LM Studio (local) and remote LLM APIs (OpenAI, Anthropic, custom) via configurable provider.

**Context:**
- AI tone adjustment requires LLM
- LM Studio provides local LLM with privacy
- Remote APIs (GPT-4o-mini, Claude Haiku) offer better quality
- Users should choose based on their priorities (privacy vs quality)

**Consequences:**
- ✅ Pro: Flexibility for users (privacy or quality)
- ✅ Pro: Free option (LM Studio) available
- ✅ Pro: Better quality available for users willing to pay
- ❌ Con: More complex implementation (multiple providers)
- ❌ Con: Users must configure LLM settings

**Alternatives Considered:**
- Local-only (LM Studio): Too limited in quality
- Cloud-only: Violates privacy-first principle
- No LLM (basic transcription only): Missing key differentiator vs VoiceFlow

---

### ADR-003: Electron for Desktop UI

**Status:** Accepted
**Date:** 2025-11-01
**Decision:** Use Electron (React + TypeScript) for desktop application.

**Context:**
- Need cross-platform support (Windows MVP, macOS/Linux later)
- System tray integration required
- Hotkey detection and text injection need OS access

**Consequences:**
- ✅ Pro: Cross-platform with single codebase
- ✅ Pro: Rich ecosystem (React, TypeScript, many libraries)
- ✅ Pro: System tray and OS integration well-supported
- ✅ Pro: Team familiar with web technologies
- ❌ Con: Large bundle size (~200MB installer)
- ❌ Con: Higher memory usage vs native apps
- ❌ Con: Slower startup than native

**Alternatives Considered:**
- Tauri: Smaller size, but less mature ecosystem and community
- Native (C#/WPF, Swift): Higher quality, but separate codebases for each OS
- Qt/Python: Good cross-platform, but less modern UI capabilities

---

### ADR-004: SQLite for Local Storage

**Status:** Accepted
**Date:** 2025-11-01
**Decision:** Use SQLite for storing transcriptions, meetings, dictionary, and settings.

**Context:**
- Need local data persistence
- Full-text search required for meeting transcripts
- No need for multi-user concurrency (single-user desktop app)

**Consequences:**
- ✅ Pro: Embedded (no separate database server)
- ✅ Pro: Simple setup and deployment
- ✅ Pro: FTS5 for full-text search
- ✅ Pro: Excellent performance for single-user
- ✅ Pro: Cross-platform, widely supported
- ❌ Con: No native network access (but not needed)
- ❌ Con: Limited concurrency (but single-user app)

**Alternatives Considered:**
- PostgreSQL: Overkill for desktop app, requires separate server
- MongoDB: NoSQL not needed, heavier than SQLite
- JSON files: No query capabilities, no full-text search

---

### ADR-005: Meeting Transcription in MVP

**Status:** Accepted
**Date:** 2025-11-01
**Decision:** Include meeting transcription with speaker diarization in Phase 1 MVP.

**Context:**
- User explicitly requested meeting transcription in MVP
- Arabic university lectures lack good transcription tools (high demand)
- Combining dictation + meetings in one tool is strong differentiator
- Pyannote.audio provides state-of-the-art speaker diarization

**Consequences:**
- ✅ Pro: Stronger product (replaces both Wispr Flow + Otter.ai)
- ✅ Pro: Addresses Arabic education market (unique opportunity)
- ✅ Pro: Higher user value from day 1
- ❌ Con: More complex MVP (two modes instead of one)
- ❌ Con: Larger model downloads (Whisper + Pyannote)
- ❌ Con: Longer development time

**Alternatives Considered:**
- Phase 2: Rejected due to user requirement and market opportunity
- Third-party integration (Otter.ai API): Not local-first, costs money

---

### ADR-006: Arabic as Primary Language

**Status:** Accepted
**Date:** 2025-11-01
**Decision:** Prioritize Arabic language support as primary feature, with English as secondary.

**Context:**
- User's customers are Arabic-speaking
- Major market gap: few tools support Arabic well
- 400M+ Arabic speakers globally (MENA + diaspora)
- Whisper large-v3 has excellent Arabic support

**Consequences:**
- ✅ Pro: Unique market position (Arabic-first transcription)
- ✅ Pro: Less competition in Arabic market
- ✅ Pro: High demand in MENA region
- ✅ Pro: Natural extension to other RTL languages (Urdu, Farsi)
- ❌ Con: UI complexity (RTL support, bidirectional text)
- ❌ Con: Testing requires Arabic-speaking testers
- ❌ Con: Smaller initial market than English-first

**Alternatives Considered:**
- English-first: Larger market but more competition
- Multi-language equal priority: Too complex for MVP

---

_Generated by BMAD Decision Architecture Workflow v1.3.2_
_Date: 2025-11-01_
_For: BMad_
