# Transcriber App - Quick Start Guide

**Status:** MVP Complete (95%) - Ready for Testing
**Date:** 2025-11-01

---

## Prerequisites

### System Requirements
- **OS:** Windows 10/11 (macOS/Linux planned for Phase 2)
- **RAM:** 8GB minimum (16GB recommended)
- **Storage:** 10GB free space (for ML models)
- **Python:** 3.9 or higher
- **Node.js:** 18.x or higher
- **GPU:** Optional but recommended (CUDA-compatible for faster transcription)

### Windows-Specific Setup
1. **Enable Stereo Mix** (for online meeting recording):
   - Right-click sound icon in taskbar → "Sounds"
   - Go to "Recording" tab
   - Right-click empty space → "Show Disabled Devices"
   - Right-click "Stereo Mix" → "Enable"
   - Set as default device

2. **Install Visual C++ Build Tools** (for some Python packages):
   - Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/

---

## Installation

### Step 1: Install Python Dependencies

```bash
# Navigate to project root
cd C:\Users\sulta\code\transcriber

# Install all dependencies (this will take 10-15 minutes)
pip install -r requirements.txt
```

**Note:** WhisperX installation may take a while as it builds from source.

### Step 2: Set Up Environment Variables

```bash
# Copy environment template
cp .env.example .env
```

Edit `.env` file and add your HuggingFace token (required for Pyannote models):
```
HUGGINGFACE_TOKEN=your_token_here
```

Get your token from: https://huggingface.co/settings/tokens

### Step 3: Download ML Models

```bash
# Download Whisper and Pyannote models (~3.5GB)
cd backend
python scripts/download_models.py
```

This downloads:
- WhisperX large-v3 model (~3GB)
- Pyannote speaker diarization model (~500MB)

### Step 4: Install Frontend Dependencies

```bash
cd frontend
npm install
```

---

## Running the Application

### Terminal 1: Start Backend

```bash
cd backend
python main.py
```

Expected output:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Terminal 2: Start Frontend

```bash
cd frontend
npm run dev
```

Expected output:
```
VITE v5.x.x  ready in xxx ms

➜  Local:   http://localhost:5173/
➜  Network: use --host to expose
```

### Access the Application

Open your browser and navigate to: http://localhost:5173/

---

## Quick Verification

### 1. Backend Health Check

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "database": {
    "connected": true,
    "path": "C:\\Users\\sulta\\Documents\\Transcriber\\transcriber.db",
    "size_mb": 0.01,
    "meeting_count": 0
  },
  "services": {
    "transcription_pipeline": "initialized",
    "meeting_service": "initialized",
    "dictation_service": "initialized",
    "settings_service": "initialized"
  }
}
```

### 2. Run Verification Script

```bash
python verify_implementation.py
```

All 19 checks should pass.

### 3. Check Database

The database should be automatically created at:
```
C:\Users\sulta\Documents\Transcriber\transcriber.db
```

---

## Testing Features

### Feature 1: Hotkey Dictation

1. Click on **"Dictation"** tab
2. Choose recording mode:
   - **Push-to-talk:** Hold `Ctrl+Shift+Space` while speaking
   - **Click-to-record:** Click "Start Recording" button
3. Speak clearly in English or Arabic
4. Release hotkey or click "Stop Recording"
5. Wait for transcription to appear
6. Optional: Enable "AI Tone Adjustment" with context

**Test Cases:**
- Test with English speech
- Test with Arabic speech
- Test with mixed English/Arabic
- Test AI tone adjustment (requires LLM setup)
- Test copy to clipboard

### Feature 2: Online Meeting Recording

1. Click on **"Online Meeting"** tab
2. Select **"Stereo Mix"** from audio source dropdown
3. Click **"Start Recording"**
4. Join a Zoom/Teams/Google Meet call
5. Speak or let others speak
6. Watch live transcript appear
7. Click **"Stop Recording"** when done
8. Meeting is automatically saved

**Test Cases:**
- Test with Zoom meeting
- Test with Teams meeting
- Test with Google Meet
- Test real-time transcription accuracy
- Test speaker diarization (labels speakers as SPEAKER_00, SPEAKER_01, etc.)

### Feature 3: Automatic Meeting Detection

1. In **"Online Meeting"** tab
2. Enable **"Automatic Meeting Detection"** toggle
3. Click **"Calibrate"** to set threshold
4. Join a meeting - recording starts automatically
5. Leave meeting - recording stops after 5 minutes of silence

**Test Cases:**
- Test auto-start when audio detected
- Test auto-stop after silence timeout
- Test calibration with different ambient noise levels
- Test monitoring status indicators

### Feature 4: Meeting Management

1. Click on **"Meetings"** tab
2. View list of recorded meetings
3. Use search box to filter by title/date
4. Sort by date, duration, or title
5. Click on a meeting to view details
6. In viewer:
   - Play audio
   - Click on transcript segments to seek
   - Edit speaker labels
   - Search within transcript
   - Export to Markdown/TXT/PDF

**Test Cases:**
- Test search functionality
- Test sorting options
- Test pagination (record 20+ meetings)
- Test meeting deletion
- Test audio playback
- Test click-to-seek
- Test speaker label editing
- Test export formats

### Feature 5: Settings

1. Click settings icon in top-right
2. Navigate through 6 tabs:
   - **LLM Configuration:** Set up LM Studio/OpenAI/Anthropic
   - **Audio:** Configure sample rate and quality
   - **Auto-Detection:** Adjust thresholds and timeouts
   - **Language:** Set default language and UI language
   - **Storage:** View usage, clear old recordings
   - **Hotkey:** View current hotkey (customization coming soon)

**Test Cases:**
- Test LLM connection (requires LM Studio running)
- Test changing UI language (English ↔ Arabic)
- Test adjusting detection threshold
- Test storage usage calculation
- Test clearing old recordings

### Feature 6: Internationalization

1. Click language toggle button (globe icon)
2. Switch between English and Arabic
3. Verify all UI elements translate
4. In Arabic mode, verify RTL layout

**Test Cases:**
- Test English UI
- Test Arabic UI with RTL
- Test language persistence
- Test transcription in both languages

---

## Troubleshooting

### Issue: Backend fails to start

**Solution:**
```bash
# Check Python version
python --version  # Should be 3.9+

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Issue: "Stereo Mix not found"

**Solution:**
- Enable Stereo Mix in Windows sound settings (see Prerequisites)
- Or use VB-Audio Virtual Cable: https://vb-audio.com/Cable/

### Issue: Transcription is slow

**Solution:**
- Use GPU acceleration (install CUDA)
- Use smaller Whisper model (edit backend config)
- Close other applications

### Issue: Database not created

**Solution:**
```bash
# Manually create directory
mkdir C:\Users\sulta\Documents\Transcriber

# Restart backend
cd backend
python main.py
```

### Issue: Frontend can't connect to backend

**Solution:**
- Verify backend is running on port 8000
- Check firewall settings
- Check browser console for CORS errors

---

## Development Workflow

### Backend Development

```bash
# Run with auto-reload
cd backend
uvicorn main:app --reload

# Run tests
pytest

# Format code
black .

# Lint code
flake8 .
```

### Frontend Development

```bash
# Run with hot-reload
cd frontend
npm run dev

# Build for production
npm run build

# Type check
npm run type-check
```

### Electron Build

```bash
# Build desktop app
cd frontend
npm run electron:build

# Output: frontend/dist/Transcriber-Setup-1.0.0.exe
```

---

## Performance Benchmarks

### Transcription Speed
- **With GPU:** ~70x realtime (10 min audio → ~8 seconds)
- **CPU only:** ~5-10x realtime (10 min audio → ~1-2 minutes)

### Storage Usage
- **Audio files:** ~15-30 MB per hour (WebM/Opus)
- **Database:** ~1-2 MB per 100 meetings
- **ML models:** ~3.5 GB (one-time download)

### RAM Usage
- **Backend:** 2-4 GB (depending on model loaded)
- **Frontend:** 200-500 MB
- **Total:** 3-5 GB during active transcription

---

## Next Steps

### For Testing
1. Follow `docs/TESTING_GUIDE.md` for comprehensive test cases
2. Test all 27 scenarios
3. Report bugs as GitHub issues

### For Production
1. Complete testing phase
2. Fix any critical bugs
3. Build Electron app
4. Create installer
5. Prepare for public launch

### For Contribution
1. Fork the repository
2. Create feature branch
3. Make changes
4. Submit pull request

---

## Support & Resources

### Documentation
- **Full Documentation:** See `docs/` folder
- **API Reference:** http://localhost:8000/docs (when backend running)
- **Testing Guide:** `docs/TESTING_GUIDE.md`
- **Implementation Status:** `docs/implementation-status.md`

### Getting Help
- **GitHub Issues:** Report bugs and request features
- **Discussions:** Ask questions and share ideas

### Credits
- **WhisperX:** https://github.com/m-bain/whisperX
- **Pyannote.audio:** https://github.com/pyannote/pyannote-audio
- **FastAPI:** https://fastapi.tiangolo.com/
- **React:** https://react.dev/
- **Electron:** https://www.electronjs.org/

---

**Status:** Ready for comprehensive testing and user feedback.

**Last Updated:** 2025-11-01
