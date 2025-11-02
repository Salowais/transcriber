# Deploy Transcriber Backend to ARM64 Linux

**Target:** 192.168.70.118 (sultan@192.168.70.118)

This guide helps you deploy the transcriber backend to your ARM64 Linux machine where PyTorch and WhisperX can actually be installed.

---

## Step 1: Copy Project to Remote Machine

From your Windows machine:

```bash
# Option A: Using SCP
scp -r C:\Users\sulta\code\transcriber sultan@192.168.70.118:~/

# Option B: Using rsync (if available)
rsync -avz C:\Users\sulta\code\transcriber/ sultan@192.168.70.118:~/transcriber/

# Option C: Manual - SSH in and clone from Git
ssh sultan@192.168.70.118
cd ~
git clone <your-repo-url> transcriber
```

---

## Step 2: SSH into Remote Machine

```bash
ssh sultan@192.168.70.118
# Password: 1157soso
```

---

## Step 3: Install System Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python 3.9+ and pip
sudo apt install -y python3 python3-pip python3-venv

# Install audio libraries (for sounddevice)
sudo apt install -y libportaudio2 libportaudio-dev

# Install ffmpeg (for audio processing)
sudo apt install -y ffmpeg

# Install build tools (for compiling packages)
sudo apt install -y build-essential
```

---

## Step 4: Set Up Python Environment

```bash
cd ~/transcriber

# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip
```

---

## Step 5: Install PyTorch for ARM64 Linux

```bash
# Install PyTorch with CPU support (ARM64 Linux is supported!)
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
```

---

## Step 6: Install Transcription Dependencies

```bash
# Install WhisperX
pip install git+https://github.com/m-bain/whisperX.git

# Install Pyannote for speaker diarization
pip install pyannote.audio==3.1.1

# Install other required packages
pip install -r backend/requirements.txt
```

If requirements.txt causes issues, install individually:
```bash
pip install fastapi==0.109.0
pip install uvicorn[standard]==0.27.0
pip install aiosqlite==0.19.0
pip install httpx==0.26.0
pip install openai==1.10.0
pip install python-dotenv==1.0.0
pip install pydantic==2.5.3
pip install pydantic-settings==2.1.0
pip install soundfile==0.12.1
pip install sounddevice==0.4.6
pip install librosa==0.10.1
```

---

## Step 7: Set Up Environment Variables

```bash
cd ~/transcriber/backend

# Copy environment template
cp .env.example .env

# Edit .env file
nano .env
```

Add your HuggingFace token:
```
HUGGINGFACE_TOKEN=your_token_here
```

Get token from: https://huggingface.co/settings/tokens

---

## Step 8: Update Backend to Use Real Models

The backend currently uses mock modules. Update imports:

```bash
# Edit main.py
nano backend/main.py
```

Change line 23 from:
```python
from core.transcription_pipeline_mock import TranscriptionPipeline
```

To:
```python
from core.transcription import TranscriptionPipeline
```

Do the same for these files:
- `backend/services/dictation_service.py` (line 11)
- `backend/services/meeting_service.py` (line 16)
- `backend/services/online_meeting_service.py` (line 11)

---

## Step 9: Download ML Models

```bash
cd ~/transcriber/backend

# Download Whisper large-v3 model (~3GB)
python -c "import whisperx; whisperx.load_model('large-v3', device='cpu')"

# Accept Pyannote terms and download diarization model
# You may need to accept terms at: https://huggingface.co/pyannote/speaker-diarization
```

---

## Step 10: Start Backend Server

```bash
cd ~/transcriber/backend
source ../venv/bin/activate

# Run on all interfaces so Windows can connect
python main.py --host 0.0.0.0 --port 8000
```

Or use uvicorn directly:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

---

## Step 11: Test from Windows

From your Windows machine:

```bash
# Test health endpoint
curl http://192.168.70.118:8000/health

# Expected response: {"status": "healthy", ...}
```

---

## Step 12: Update Frontend to Use Remote Backend

On your Windows machine, edit:

`frontend/src/config.ts` (create if doesn't exist):
```typescript
export const API_BASE_URL = 'http://192.168.70.118:8000'
```

Then update frontend API calls to use this base URL instead of `http://localhost:8000`.

---

## Running as a Service (Optional)

To keep the backend running permanently:

```bash
# Create systemd service
sudo nano /etc/systemd/system/transcriber.service
```

Add:
```ini
[Unit]
Description=Transcriber Backend
After=network.target

[Service]
Type=simple
User=sultan
WorkingDirectory=/home/sultan/transcriber/backend
Environment="PATH=/home/sultan/transcriber/venv/bin"
ExecStart=/home/sultan/transcriber/venv/bin/python main.py --host 0.0.0.0
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable transcriber
sudo systemctl start transcriber
sudo systemctl status transcriber
```

---

## Troubleshooting

### Port Already in Use
```bash
# Find what's using port 8000
sudo lsof -i :8000

# Kill it
sudo kill -9 <PID>
```

### Permission Denied for Audio
```bash
# Add user to audio group
sudo usermod -a -G audio sultan

# Log out and back in
```

### Out of Memory
```bash
# Check memory
free -h

# Use smaller Whisper model
# Edit backend code to use 'medium' or 'small' instead of 'large-v3'
```

### Models Not Downloading
```bash
# Set HuggingFace cache location
export HF_HOME=~/transcriber/models

# Try manual download
huggingface-cli download openai/whisper-large-v3
```

---

## Firewall Configuration

If you can't connect from Windows:

```bash
# Allow port 8000
sudo ufw allow 8000/tcp

# Or disable firewall temporarily for testing
sudo ufw disable
```

---

## Quick Deploy Script

Save this as `deploy.sh` on the remote machine:

```bash
#!/bin/bash
set -e

echo "🚀 Deploying Transcriber Backend..."

# Activate venv
source ~/transcriber/venv/bin/activate

# Update code (if using git)
cd ~/transcriber
git pull

# Install/update dependencies
pip install -r backend/requirements.txt

# Restart service
sudo systemctl restart transcriber

echo "✅ Deployment complete!"
echo "📊 Check status: sudo systemctl status transcriber"
echo "📋 View logs: sudo journalctl -u transcriber -f"
```

Make executable:
```bash
chmod +x deploy.sh
```

---

## Summary

1. Copy project to remote machine
2. SSH in: `ssh sultan@192.168.70.118`
3. Install system dependencies
4. Create Python venv
5. Install PyTorch + WhisperX
6. Update code to use real models
7. Download ML models
8. Start backend on 0.0.0.0:8000
9. Test from Windows
10. Update frontend to use remote backend

**Result:** Full transcription working with real ML models on ARM64 Linux!
