#!/bin/bash
# Temporary deployment script with password
# This will be deleted after deployment

export SSHPASS='1157soso'

# Function to run remote commands
remote_exec() {
    sshpass -e ssh -o StrictHostKeyChecking=no sultan@192.168.70.118 "$@"
}

# Function to copy files
remote_copy() {
    sshpass -e scp -o StrictHostKeyChecking=no -r "$1" sultan@192.168.70.118:"$2"
}

echo "🚀 Starting deployment to 192.168.70.118..."

# Test connection
echo "📡 Testing connection..."
if ! remote_exec "echo 'Connected successfully'"; then
    echo "❌ Failed to connect. Please check credentials."
    exit 1
fi

echo "✅ Connection successful!"

# Copy backend files
echo "📦 Copying backend files..."
remote_copy "backend" "~/transcriber/"

# Copy requirements
echo "📦 Copying requirements..."
remote_copy "requirements.txt" "~/transcriber/"
remote_copy ".env.example" "~/transcriber/backend/"

echo "✅ Files copied successfully!"

# Install system dependencies
echo "📥 Installing system dependencies..."
remote_exec "sudo apt update && sudo apt install -y python3 python3-pip python3-venv libportaudio2 libportaudio-dev ffmpeg build-essential"

# Create virtual environment
echo "🐍 Setting up Python environment..."
remote_exec "cd ~/transcriber && python3 -m venv venv"

# Install PyTorch
echo "🔥 Installing PyTorch for ARM64 Linux..."
remote_exec "cd ~/transcriber && source venv/bin/activate && pip install --upgrade pip && pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu"

# Install WhisperX and dependencies
echo "🎙️ Installing WhisperX..."
remote_exec "cd ~/transcriber && source venv/bin/activate && pip install git+https://github.com/m-bain/whisperX.git"

echo "📦 Installing other dependencies..."
remote_exec "cd ~/transcriber && source venv/bin/activate && pip install fastapi==0.109.0 uvicorn[standard]==0.27.0 aiosqlite==0.19.0 httpx==0.26.0 python-dotenv==1.0.0 pydantic==2.5.3 soundfile==0.12.1 sounddevice==0.4.6"

echo "✅ Deployment complete!"
echo "🌐 Backend should be accessible at: http://192.168.70.118:8000"
