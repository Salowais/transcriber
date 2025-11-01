#!/usr/bin/env python3
"""
Model Download Script

Downloads required ML models:
- Whisper large-v3 (~3GB)
- Pyannote speaker diarization (~500MB)

Total: ~3.5GB
"""

import os
import sys
from pathlib import Path


def download_whisper_model():
    """Download Whisper model"""
    print("📦 Downloading Whisper large-v3 model...")
    print("   Size: ~3GB")
    print("   This will take several minutes depending on your internet speed...")

    import whisperx

    # Download model (it will be cached in ~/.cache/whisper)
    model = whisperx.load_model(
        "large-v3",
        device="cpu",  # Just download, don't load to GPU yet
        compute_type="int8"
    )

    print("✅ Whisper model downloaded")


def download_pyannote_model():
    """Download Pyannote speaker diarization model"""
    print("\n📦 Downloading Pyannote speaker diarization model...")
    print("   Size: ~500MB")
    print("   Requires HuggingFace token (set HF_TOKEN environment variable)")

    # Check for HF token
    hf_token = os.getenv("HF_TOKEN")
    if not hf_token:
        print("\n⚠️  WARNING: HF_TOKEN not set!")
        print("   1. Go to https://huggingface.co/settings/tokens")
        print("   2. Create a token")
        print("   3. Accept pyannote/speaker-diarization terms: https://huggingface.co/pyannote/speaker-diarization-3.1")
        print("   4. Set HF_TOKEN environment variable")
        print("\n   Skipping Pyannote download...")
        return

    from pyannote.audio import Pipeline

    # Download model
    pipeline = Pipeline.from_pretrained(
        "pyannote/speaker-diarization-3.1",
        use_auth_token=hf_token
    )

    print("✅ Pyannote model downloaded")


def check_disk_space():
    """Check if there's enough disk space"""
    import shutil

    # Check home directory (where models are cached)
    home = Path.home()
    stat = shutil.disk_usage(home)

    free_gb = stat.free / (1024**3)

    print(f"\n💾 Available disk space: {free_gb:.1f} GB")

    if free_gb < 5:
        print("⚠️  WARNING: Less than 5GB free space!")
        print("   You may not have enough space to download models.")
        response = input("   Continue anyway? (y/n): ")
        if response.lower() != 'y':
            sys.exit(1)


def main():
    """Main download function"""
    print("=" * 60)
    print("Transcriber Model Download")
    print("=" * 60)

    # Check disk space
    check_disk_space()

    # Download Whisper
    try:
        download_whisper_model()
    except Exception as e:
        print(f"❌ Failed to download Whisper model: {e}")
        sys.exit(1)

    # Download Pyannote
    try:
        download_pyannote_model()
    except Exception as e:
        print(f"❌ Failed to download Pyannote model: {e}")
        print("   You can continue without speaker diarization.")
        print("   Meeting transcription will still work, but without speaker labels.")

    print("\n" + "=" * 60)
    print("✅ Model download complete!")
    print("=" * 60)
    print("\nYou can now run:")
    print("  cd backend")
    print("  uvicorn main:app --reload")


if __name__ == "__main__":
    main()
