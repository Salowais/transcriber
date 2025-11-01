# Development Guide

This guide will help you set up the development environment and start working on Transcriber.

## Prerequisites

### Required Software

1. **Python 3.9+**
   - Download from [python.org](https://www.python.org/downloads/)
   - Verify: `python --version`

2. **Node.js 18+**
   - Download from [nodejs.org](https://nodejs.org/)
   - Verify: `node --version` and `npm --version`

3. **Git**
   - Download from [git-scm.com](https://git-scm.com/)
   - Verify: `git --version`

### Recommended

- **CUDA** (if you have NVIDIA GPU for faster transcription)
- **8GB+ RAM** for running ML models
- **10GB disk space** for models

## Initial Setup

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/transcriber.git
cd transcriber
```

### 2. Set Up Python Backend

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Edit .env and set your HuggingFace token
# Get token from: https://huggingface.co/settings/tokens
# Accept terms: https://huggingface.co/pyannote/speaker-diarization-3.1
```

### 3. Download ML Models

```bash
# This will download ~3.5GB of models
python scripts/download_models.py
```

**Note:** You need a HuggingFace token for Pyannote models. Set `HF_TOKEN` in your `.env` file.

### 4. Set Up Frontend

```bash
cd frontend

# Install dependencies
npm install

# Return to root
cd ..
```

## Running the Application

You'll need **two terminal windows**:

### Terminal 1: Python Backend

```bash
# Activate virtual environment
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# Start backend server
cd backend
uvicorn main:app --reload
```

The backend will run on `http://localhost:8000`

### Terminal 2: Electron Frontend

```bash
cd frontend
npm run dev
```

The Electron app will launch automatically.

## Development Workflow

### Backend Development

The Python backend is organized as follows:

```
backend/
├── main.py              # FastAPI entry point
├── core/
│   ├── transcription.py # WhisperX pipeline
│   ├── diarization.py   # Pyannote speaker diarization
│   └── llm_client.py    # LLM integration
├── services/
│   ├── dictation_service.py  # Hotkey mode
│   └── meeting_service.py    # Meeting mode
└── utils/
    ├── database.py      # SQLite database
    └── arabic.py        # Arabic text handling
```

**Key files to modify:**
- `main.py` - Add new API endpoints
- `core/transcription.py` - Modify transcription logic
- `services/` - Change business logic for dictation/meetings

**Testing the API:**

```bash
# Health check
curl http://localhost:8000

# API docs (Swagger)
open http://localhost:8000/docs
```

### Frontend Development

The Electron + React frontend is organized as follows:

```
frontend/
├── electron/
│   ├── main.js      # Electron main process (system tray, hotkeys)
│   └── preload.js   # IPC bridge
└── src/
    ├── App.tsx      # Main React component
    ├── i18n/        # Translations (English, Arabic)
    └── components/  # React components
```

**Key files to modify:**
- `electron/main.js` - System tray, global hotkeys, window management
- `src/App.tsx` - Main UI logic
- `src/i18n/ar.json` - Arabic translations
- `src/i18n/en.json` - English translations

**Hot Reload:**
Both backend (FastAPI) and frontend (Vite) support hot reload. Your changes will appear automatically.

## LLM Integration

### Using LM Studio (Local Development)

1. Download [LM Studio](https://lmstudio.ai/)
2. Download a model (recommended: `TheBloke/Mistral-7B-Instruct-v0.2-GGUF`)
3. Start LM Studio local server (default: `http://localhost:1234`)
4. In `.env`, set:
   ```
   LLM_PROVIDER=lm_studio
   LLM_BASE_URL=http://localhost:1234/v1
   ```

### Using Remote API (Production)

**OpenAI:**
```
LLM_PROVIDER=openai
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4
```

**Anthropic:**
```
LLM_PROVIDER=anthropic
LLM_API_KEY=sk-ant-...
LLM_MODEL=claude-3-5-sonnet-20241022
```

## Testing

### Backend Tests

```bash
cd backend
pytest
```

### Frontend Tests

```bash
cd frontend
npm test
```

## Building for Production

### Build Frontend

```bash
cd frontend
npm run build
npm run build:electron
```

This creates a Windows installer in `frontend/dist/`.

### Package Backend

Backend is bundled with the Electron app. ML models need to be downloaded separately by end users.

## Common Issues

### Issue: WhisperX installation fails

**Solution:** Install build tools
- Windows: Install [Visual Studio Build Tools](https://visualstudio.microsoft.com/downloads/#build-tools-for-visual-studio-2022)
- macOS: `xcode-select --install`
- Linux: `sudo apt-get install build-essential`

### Issue: CUDA out of memory

**Solution:** Use CPU instead
```
DEVICE=cpu
```

in `.env`

### Issue: Pyannote model download fails

**Solution:**
1. Get HuggingFace token: https://huggingface.co/settings/tokens
2. Accept model terms: https://huggingface.co/pyannote/speaker-diarization-3.1
3. Set `HF_TOKEN` in `.env`

### Issue: Hotkey doesn't work

**Solution:** Check if another app is using the same hotkey (Ctrl+Shift+Space)

## Project Structure

```
transcriber/
├── backend/           # Python FastAPI backend
├── frontend/          # Electron + React frontend
├── docs/              # Product specs, architecture
├── scripts/           # Utility scripts (model download)
├── models/            # ML models (gitignored, 3.5GB)
├── bmad/              # BMAD methodology files
├── .env.example       # Environment variables template
├── requirements.txt   # Python dependencies
└── README.md          # Project overview
```

## Next Steps

1. **Implement Audio Capture** - Add microphone recording in Electron
2. **Implement Text Injection** - Use Win32 API to inject text at cursor
3. **Implement Meeting UI** - Create React components for meeting transcription
4. **Add Settings Page** - LLM config, hotkey customization, language selection
5. **Implement Database** - Initialize SQLite on app startup
6. **Add Export** - Meeting transcript export (Markdown, PDF)

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Electron Documentation](https://www.electronjs.org/docs)
- [React Documentation](https://react.dev/)
- [WhisperX GitHub](https://github.com/m-bain/whisperX)
- [Pyannote Audio](https://github.com/pyannote/pyannote-audio)

## Contributing

See `CONTRIBUTING.md` for guidelines (to be created).

## License

[To be determined - suggest MIT or Apache 2.0]
