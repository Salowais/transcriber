# Transcriber (Working Title)

> Free and open-source AI-powered voice-to-text transcription with Arabic-first language support

## Overview

Transcriber is a cross-platform desktop application that transforms spoken thoughts into polished, context-aware text 4x faster than typing. Built with privacy-first local processing and strong Arabic language support.

## Features

### Dual-Mode Operation
- **Hotkey Dictation Mode**: Press a hotkey, speak, and instantly inject transcribed text at your cursor
- **Meeting Transcription Mode**: Record long meetings/lectures with speaker diarization and timestamped transcripts

### Language Support
- **Arabic-first**: Native Modern Standard Arabic transcription with RTL text support
- **Code-switching**: Handles Arabic-English mixing seamlessly
- **100+ languages**: Powered by Whisper large-v3

### AI-Powered Editing
- Context-aware tone adjustment (professional for emails, casual for Slack)
- Automatic filler word removal
- Text reformatting based on destination app

### Privacy-First
- 100% local audio processing
- No cloud uploads (audio never leaves your device)
- Offline-capable

## Tech Stack

- **Backend**: Python 3.9+, FastAPI, WhisperX, Pyannote.audio
- **Frontend**: Electron, React, TypeScript, Tailwind CSS
- **ML Models**: Whisper large-v3, Pyannote speaker diarization
- **LLM**: LM Studio (local) or Remote API support

## Getting Started

### Prerequisites

- Python 3.9+
- Node.js 18+
- npm or yarn
- 8GB+ RAM recommended
- 10GB disk space for models

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/transcriber.git
cd transcriber

# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd frontend
npm install

# Download ML models (3.5GB)
python scripts/download_models.py
```

### Development

```bash
# Terminal 1: Start Python backend
cd backend
uvicorn main:app --reload

# Terminal 2: Start Electron frontend
cd frontend
npm run dev
```

## Project Structure

```
transcriber/
├── backend/              # Python backend
│   ├── core/            # Core transcription logic
│   ├── services/        # Dictation and meeting services
│   └── utils/           # Utilities (Arabic text handling)
├── frontend/            # Electron + React frontend
│   ├── electron/        # Electron main process
│   └── src/             # React components
├── models/              # ML models (gitignored)
├── docs/                # Documentation and specs
└── tests/               # Unit and integration tests
```

## Documentation

- [Product Brief](docs/product-brief-flowscribe-2025-11-01.md)
- [Architecture](docs/architecture.md)
- [PRD](docs/PRD.md)
- [User Research](docs/research-user-2025-11-01.md)

## Roadmap

### Phase 1: MVP (Current)
- ✅ Hotkey dictation mode
- ✅ Meeting transcription with speaker diarization
- ✅ Arabic language support
- ✅ LLM integration (LM Studio + Remote API)
- ✅ Windows support

### Phase 2: Expansion
- [ ] macOS and Linux support
- [ ] Mobile companion apps
- [ ] Real-time streaming API
- [ ] Plugin ecosystem

### Phase 3: Collaboration
- [ ] Team workspaces
- [ ] Shared meeting libraries
- [ ] Collaborative editing

## Contributing

This is a free and open-source project. Contributions are welcome!

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

[To be determined - suggest MIT or Apache 2.0]

## Acknowledgments

- Built on [WhisperX](https://github.com/m-bain/whisperX) for fast transcription
- Powered by [Pyannote.audio](https://github.com/pyannote/pyannote-audio) for speaker diarization
- Inspired by Wispr Flow and VoiceFlow

---

**Status**: Active Development (MVP Phase)
