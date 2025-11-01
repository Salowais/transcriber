# ADR-007: System Audio Recording for Online Meetings

**Status:** Proposed
**Date:** 2025-11-01
**Deciders:** Architecture Team
**Context:** User requested ability to record audio from online meetings (Zoom, Teams, Google Meet)

---

## Context and Problem Statement

Users want to record audio from online meetings happening in browser or desktop applications (Zoom, Teams, Google Meet, etc.) and get transcriptions with speaker diarization. This requires:

1. **System audio capture** - Capture audio output from meeting applications
2. **Audio loopback** - Record "what you hear" (speakers output)
3. **Real-time transcription** - Live transcription during meeting
4. **Privacy compliance** - Ensure users have consent to record

**Challenges:**
- Different OS have different audio routing systems
- Windows: Loopback recording support
- macOS: Requires virtual audio device
- Linux: PulseAudio/PipeWire configuration
- Meeting apps may block recording via API detection

---

## Decision Drivers

- **Privacy-first:** Users must explicitly enable recording, participants should be notified
- **Platform compatibility:** Must work on Windows (MVP), macOS/Linux (Phase 2)
- **Low latency:** Real-time transcription with minimal delay
- **Audio quality:** High-quality capture for accurate transcription
- **User experience:** Simple one-click recording

---

## Considered Options

### Option 1: System Audio Loopback (SELECTED)
**Pros:**
- Captures all system audio (exactly what user hears)
- No need for microphone access
- Works with any meeting app
- High quality audio capture
- Windows: Native loopback support via WASAPI
- macOS: Virtual audio devices (BlackHole, Soundflower)
- Linux: PulseAudio monitor sources

**Cons:**
- macOS requires third-party virtual audio device
- Captures ALL system audio (music, notifications, etc.)
- User must configure audio routing on macOS

**Implementation (Windows):**
```python
# backend/core/system_audio_capture.py
import sounddevice as sd
import numpy as np

def list_loopback_devices():
    """List available loopback audio devices"""
    devices = sd.query_devices()
    loopback_devices = [
        d for d in devices
        if 'loopback' in d['name'].lower() or 'stereo mix' in d['name'].lower()
    ]
    return loopback_devices

def capture_system_audio(device_id, callback):
    """Capture system audio from loopback device"""
    with sd.InputStream(
        device=device_id,
        channels=2,  # Stereo
        samplerate=48000,
        callback=callback
    ):
        sd.sleep(1000000)  # Keep stream open
```

### Option 2: Virtual Audio Cable
**Pros:**
- More control over audio routing
- Can isolate specific applications

**Cons:**
- Requires separate software installation
- Complex user setup
- Not free on all platforms

**Verdict:** Rejected for MVP - Too complex for average users

### Option 3: Browser Audio Capture (Web Audio API)
**Pros:**
- Works in browser-based meetings (Meet, Teams)
- No system-level permissions needed

**Cons:**
- Only works for browser meetings, not desktop apps (Zoom app)
- Limited audio quality control
- Some browsers block tab audio capture

**Verdict:** Rejected - Inconsistent across meeting platforms

---

## Decision Outcome

**Chosen Option:** System Audio Loopback Capture

**Architecture:**

```
┌─────────────────────────────────────────────────────┐
│      Online Meeting Audio Recording Flow           │
└─────────────────────────────────────────────────────┘

1. User clicks "Record Online Meeting"
   └─> App detects system audio loopback devices

2. Auto-select loopback device OR user confirms
   └─> Windows: "Stereo Mix" or "What U Hear"
   └─> macOS: "BlackHole" (if installed)
   └─> Linux: "Monitor of [device]"

3. Start capturing system audio
   ├─> Audio stream (48kHz stereo)
   ├─> Convert to mono 16kHz for Whisper
   └─> Buffer 3-second chunks

4. Process audio in real-time
   ├─> WhisperX (transcription every 3 seconds)
   ├─> Pyannote (speaker diarization)
   └─> Send segments via WebSocket to frontend

5. Display live transcript
   └─> Update UI with each new segment

6. User stops recording
   ├─> Finalize audio file (Opus/WebM)
   ├─> Complete transcript in database
   └─> Show summary with word count, speakers
```

---

## Implementation Details

### Backend: System Audio Capture

```python
# backend/core/system_audio_capture.py
import sounddevice as sd
import numpy as np
from typing import Callable, Optional
import queue

class SystemAudioCapture:
    """Capture system audio via loopback device"""

    def __init__(self):
        self.stream = None
        self.audio_queue = queue.Queue()

    def list_loopback_devices(self):
        """Find available loopback devices"""
        devices = sd.query_devices()
        loopback = []

        for idx, device in enumerate(devices):
            name_lower = device['name'].lower()
            # Windows: Stereo Mix, What U Hear, Loopback
            # macOS: BlackHole, Soundflower
            # Linux: Monitor
            if any(keyword in name_lower for keyword in [
                'stereo mix', 'what u hear', 'loopback',
                'blackhole', 'soundflower', 'monitor'
            ]):
                loopback.append({
                    'id': idx,
                    'name': device['name'],
                    'channels': device['max_input_channels'],
                    'samplerate': device['default_samplerate']
                })

        return loopback

    def start_capture(self, device_id: int, callback: Callable):
        """Start capturing system audio"""
        def audio_callback(indata, frames, time, status):
            if status:
                print(f"Audio callback status: {status}")

            # Convert stereo to mono if needed
            if indata.shape[1] == 2:
                mono = indata.mean(axis=1)
            else:
                mono = indata[:, 0]

            # Add to queue for processing
            self.audio_queue.put(mono.copy())

            # Call user callback
            callback(mono)

        self.stream = sd.InputStream(
            device=device_id,
            channels=2,  # Stereo capture
            samplerate=48000,
            callback=audio_callback,
            blocksize=4096
        )

        self.stream.start()

    def stop_capture(self):
        """Stop audio capture"""
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

    def get_audio_chunk(self, duration_seconds: float = 3.0):
        """Get buffered audio chunk"""
        sample_rate = 48000
        samples_needed = int(sample_rate * duration_seconds)
        chunk = []

        while len(chunk) < samples_needed:
            try:
                data = self.audio_queue.get(timeout=0.1)
                chunk.extend(data)
            except queue.Empty:
                break

        return np.array(chunk[:samples_needed]) if chunk else None
```

### Backend: Real-Time Transcription Service

```python
# backend/services/online_meeting_service.py
from core.system_audio_capture import SystemAudioCapture
from core.transcription import TranscriptionPipeline
from core.diarization import SpeakerDiarizer
import asyncio
import time

class OnlineMeetingService:
    """Service for recording and transcribing online meetings"""

    def __init__(self, transcription_pipeline, diarizer):
        self.audio_capture = SystemAudioCapture()
        self.pipeline = transcription_pipeline
        self.diarizer = diarizer
        self.active_meeting = None
        self.audio_buffer = []

    async def start_recording(self, meeting_id: int, device_id: int):
        """Start recording online meeting"""
        self.active_meeting = meeting_id

        def audio_callback(audio_chunk):
            """Called for each audio chunk captured"""
            self.audio_buffer.append(audio_chunk)

        # Start system audio capture
        self.audio_capture.start_capture(device_id, audio_callback)

        # Start background transcription task
        asyncio.create_task(self._process_audio_loop())

    async def _process_audio_loop(self):
        """Background task: process audio every 3 seconds"""
        while self.active_meeting:
            await asyncio.sleep(3)  # Wait 3 seconds

            # Get 3-second chunk from buffer
            audio_chunk = self.audio_capture.get_audio_chunk(3.0)

            if audio_chunk is not None and len(audio_chunk) > 0:
                # Transcribe
                result = await self.pipeline.transcribe(
                    audio_chunk,
                    language=None  # Auto-detect
                )

                # Save segment to database
                await self._save_segment(
                    meeting_id=self.active_meeting,
                    text=result['text'],
                    timestamp=time.time(),
                    confidence=result['confidence']
                )

                # Emit event to frontend (via WebSocket)
                await self._emit_transcript_update(result)

    async def stop_recording(self):
        """Stop recording and finalize"""
        # Stop audio capture
        self.audio_capture.stop_capture()

        # Process remaining audio
        remaining_audio = self.audio_capture.get_audio_chunk()
        if remaining_audio is not None:
            result = await self.pipeline.transcribe(remaining_audio)
            await self._save_segment(
                self.active_meeting,
                result['text'],
                time.time(),
                result['confidence']
            )

        # Run speaker diarization on full meeting
        await self._run_diarization(self.active_meeting)

        self.active_meeting = None
        self.audio_buffer = []
```

### Frontend: Online Meeting Recorder UI

```typescript
// frontend/src/components/OnlineMeetingRecorder.tsx
import { useState, useEffect } from 'react';

const OnlineMeetingRecorder = () => {
  const [devices, setDevices] = useState([]);
  const [selectedDevice, setSelectedDevice] = useState(null);
  const [recording, setRecording] = useState(false);
  const [transcript, setTranscript] = useState([]);

  useEffect(() => {
    // Fetch available loopback devices
    fetch('http://localhost:8000/online-meeting/devices')
      .then(res => res.json())
      .then(data => setDevices(data.devices));
  }, []);

  const startRecording = async () => {
    const response = await fetch('http://localhost:8000/online-meeting/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        device_id: selectedDevice,
        title: 'Online Meeting'
      })
    });

    const { meeting_id } = await response.json();

    // Connect to WebSocket for live transcript
    const ws = new WebSocket('ws://localhost:8000/ws/online-meeting/' + meeting_id);

    ws.onmessage = (event) => {
      const segment = JSON.parse(event.data);
      setTranscript(prev => [...prev, segment]);
    };

    setRecording(true);
  };

  const stopRecording = async () => {
    await fetch('http://localhost:8000/online-meeting/stop', {
      method: 'POST'
    });

    setRecording(false);
  };

  return (
    <div className="online-meeting-recorder">
      <h2>Record Online Meeting</h2>

      {!recording ? (
        <div>
          <select
            value={selectedDevice}
            onChange={(e) => setSelectedDevice(e.target.value)}
          >
            <option value="">Select audio source...</option>
            {devices.map(device => (
              <option key={device.id} value={device.id}>
                {device.name}
              </option>
            ))}
          </select>

          <button onClick={startRecording} disabled={!selectedDevice}>
            Start Recording
          </button>
        </div>
      ) : (
        <div>
          <div className="recording-indicator">
            🔴 Recording...
          </div>

          <div className="live-transcript">
            {transcript.map((segment, idx) => (
              <p key={idx}>{segment.text}</p>
            ))}
          </div>

          <button onClick={stopRecording}>
            Stop Recording
          </button>
        </div>
      )}
    </div>
  );
};
```

---

## Storage Strategy

### Audio Files
- **Format:** Opus codec in WebM container (efficient, high quality)
- **Location:** User's Documents folder (`~/Documents/Transcriber/meetings/`)
- **Retention:** User-configurable (auto-delete after 30 days, or keep forever)
- **Size:** ~15-30MB per hour (compressed audio)

### Transcript Storage
- SQLite database (same as regular meetings)
- Audio filepath referenced in `meetings` table

### Optional: Raw Audio Archive
- Save raw PCM audio for reprocessing (if user enables)
- **Format:** WAV (uncompressed)
- **Size:** ~600MB per hour
- **Use case:** Reprocess with updated models in future

---

## Database Schema Update

```sql
-- Add online meeting fields to meetings table
ALTER TABLE meetings ADD COLUMN recording_type VARCHAR(20) DEFAULT 'microphone';
-- Values: 'microphone' (local mic) or 'system_audio' (online meeting)

ALTER TABLE meetings ADD COLUMN audio_path VARCHAR(500);
-- Path to recorded audio file

ALTER TABLE meetings ADD COLUMN source_application VARCHAR(100);
-- e.g., "Zoom", "Microsoft Teams", "Google Meet" (user can edit)

ALTER TABLE meetings ADD COLUMN audio_device VARCHAR(200);
-- Name of loopback device used (for troubleshooting)
```

---

## User Flow

### Recording Workflow

1. **User clicks "Record Online Meeting"**
   - App lists available loopback audio devices
   - Auto-selects if only one found

2. **User confirms audio source** (if needed)
   - Example: "Stereo Mix (Realtek)"
   - Shows brief device info

3. **User confirms recording settings**
   - Meeting title (optional)
   - Language: Auto-detect / Arabic / English
   - [x] Save audio file (default: yes)

4. **Recording starts**
   - System tray icon shows recording indicator (red dot)
   - App window shows live transcript
   - Audio waveform visualization
   - Word count and duration timer

5. **User stops recording**
   - Click "Stop" button or system tray
   - Audio saved to Documents/Transcriber/meetings/
   - Transcript finalized in database with speaker diarization
   - Summary notification: "45 min meeting, 3 speakers, 3,421 words"

### Meeting Review

- Audio player with synced transcript
- Click transcript segment → jump to audio timestamp
- Edit speaker labels ("SPEAKER_00" → "John Doe")
- Add notes or action items
- Export transcript (Markdown, PDF, TXT)

---

## Privacy and Legal Considerations

### Consent Mechanisms

1. **Recording Indicator**
   - System tray icon shows red dot
   - Optional: On-screen overlay "Recording in Progress"

2. **Participant Notification**
   - Suggest users announce recording in meeting
   - Provide template: "This meeting is being recorded for transcription purposes"

3. **Settings**
   - User must enable screen recording permission in OS
   - First-time setup wizard explains legal requirements

### Data Storage

- All recordings stored locally (no cloud upload)
- User controls retention policy
- Optional: Encrypt video files at rest

---

## Performance Considerations

### CPU/Memory Usage
- Audio capture: <5% CPU (system audio loopback)
- Transcription: Runs on GPU if available (~15-30% GPU), otherwise CPU (~30-50%)
- Speaker diarization: Runs after recording complete (~2 min per 1 hour meeting)
- Memory: ~500MB-1GB during active recording

### Optimization Strategies
1. Buffer audio in 3-second chunks (balance latency vs efficiency)
2. Use VAD (Voice Activity Detection) to skip silent periods
3. GPU acceleration for WhisperX (70x realtime on RTX 3060)
4. Async transcription to avoid blocking UI

---

## Platform-Specific Notes

### Windows (MVP)
- **Loopback device:** "Stereo Mix" (Realtek) or "What U Hear" (Creative)
- **Enable:** Control Panel → Sound → Recording → Right-click Stereo Mix → Enable
- **Works out-of-the-box** on most modern Windows systems
- sounddevice library uses WASAPI for low-latency capture

### macOS (Phase 2)
- **Requires virtual audio device:** BlackHole or Soundflower
- **Installation:** User must install BlackHole (free, open-source)
- **Setup wizard:** First-time guide to configure audio routing
- **Alternative:** Multi-output device (system audio + BlackHole)

### Linux (Phase 2)
- **PulseAudio:** Use monitor source (e.g., "Monitor of Built-in Audio")
- **PipeWire:** Native loopback support
- **Command:** `pactl list sources` to find monitor devices
- sounddevice works with both PulseAudio and PipeWire

---

## Testing Plan

1. **Unit Tests**
   - Test loopback device detection
   - Mock audio callback processing
   - Verify audio file writing (WebM/Opus)
   - Test audio chunk buffering

2. **Integration Tests**
   - End-to-end recording flow
   - WebSocket real-time transcription
   - Database persistence
   - Speaker diarization integration

3. **Manual Tests**
   - Record Zoom meeting audio
   - Record Google Meet audio
   - Record Microsoft Teams audio
   - Verify transcript accuracy (WER <5%)
   - Test with background noise (music, notifications)
   - Test with multiple speakers
   - Test with Arabic language meetings

---

## Success Metrics

- Recording starts within 2 seconds of user clicking "Start"
- Real-time transcription latency <3 seconds
- Audio file size <30MB per hour (Opus compression)
- 95%+ transcription accuracy on meeting audio
- Speaker diarization accuracy >85%

---

## Future Enhancements (Phase 2+)

1. **Multi-speaker isolation** - Use AI to separate overlapping speakers
2. **Auto-highlight action items** - Detect tasks/assignments in meeting
3. **Meeting summary** - AI-generated summary of key points and decisions
4. **Calendar integration** - Auto-start recording for scheduled meetings
5. **Live translation** - Real-time translation during international meetings
6. **Noise suppression** - Filter background noise before transcription
7. **Cloud backup** - Optional encrypted backup to user's cloud storage
8. **Meeting analytics** - Speaker time, sentiment analysis, keywords

---

## Windows Setup Guide (for users)

### Enabling Stereo Mix

1. Right-click speaker icon in taskbar → "Sounds"
2. Go to "Recording" tab
3. Right-click in empty space → "Show Disabled Devices"
4. Find "Stereo Mix" or "What U Hear"
5. Right-click → "Enable"
6. Set as default recording device (optional)

**Note:** If Stereo Mix not available:
- Update audio drivers (Realtek, Creative, etc.)
- Some laptops don't support loopback (use VoiceMeeter virtual cable)

---

## References

- [sounddevice Documentation](https://python-sounddevice.readthedocs.io/)
- [WASAPI Loopback](https://docs.microsoft.com/en-us/windows/win32/coreaudio/loopback-recording)
- [WebM Opus Codec](https://opus-codec.org/)
- [BlackHole (macOS)](https://github.com/ExistentialAudio/BlackHole)
