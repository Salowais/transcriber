# Testing Guide - Online Meeting Recording

**Last Updated:** 2025-11-01
**Feature:** Online Meeting Recording with Automatic Detection
**Status:** Ready for Testing

---

## Prerequisites

### 1. System Requirements

**Windows (MVP):**
- Windows 10/11
- Stereo Mix enabled (or other loopback device)
- Python 3.9+
- Node.js 18+
- 8GB RAM minimum
- 10GB free disk space

**Software:**
- Zoom, Teams, or Google Meet (for testing)
- ffmpeg (for WebM/Opus export)

### 2. Installation

```bash
# 1. Install Python dependencies
cd backend
pip install -r requirements.txt

# 2. Set up environment
cp .env.example .env
# Edit .env and add your HuggingFace token

# 3. Download ML models (~3.5GB)
python scripts/download_models.py

# 4. Install frontend dependencies
cd ../frontend
npm install
```

### 3. Enable Stereo Mix (Windows)

1. Right-click speaker icon in system tray
2. Select "Sounds"
3. Go to "Recording" tab
4. Right-click → "Show Disabled Devices"
5. Find "Stereo Mix" → Right-click → "Enable"
6. Set as default device (optional)

---

## Running the Application

### Terminal 1: Backend
```bash
cd backend
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

**Expected Output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
🚀 Starting Transcriber backend...
📦 Loading ML models (this may take a minute)...
✅ Backend ready!
```

### Terminal 2: Frontend
```bash
cd frontend
npm run dev
```

**Expected Output:**
```
VITE v5.x.x  ready in xxx ms
  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
```

**Electron Window:** Should open automatically showing the Transcriber app

---

## Test Plan

### Test Suite 1: Basic Functionality

#### Test 1.1: Device Detection

**Steps:**
1. Start backend and frontend
2. Navigate to "Online Meeting" tab
3. Observe device selector

**Expected:**
- Device dropdown populates with available loopback devices
- "Stereo Mix" appears in the list (if enabled)
- Device shows format info (e.g., "2ch, 48000Hz")
- If only one device, it should be auto-selected

**Pass Criteria:**
- [ ] Devices load without errors
- [ ] At least one device appears
- [ ] Device info is accurate

---

#### Test 1.2: Manual Recording Start

**Steps:**
1. Select a loopback device
2. Click "Start Recording"
3. Play test audio (YouTube video, Spotify, etc.)

**Expected:**
- Button changes to "Starting..."
- Recording starts within 2 seconds
- Red recording indicator appears
- Duration timer starts (00:00, 00:01, 00:02...)
- Live transcript panel shows "Waiting for audio..."

**Pass Criteria:**
- [ ] Recording starts without errors
- [ ] Timer increments every second
- [ ] UI updates correctly

---

#### Test 1.3: Live Transcription

**Steps:**
1. While recording, play audio with speech
2. Wait 3-5 seconds
3. Observe transcript panel

**Expected:**
- Transcript segments appear in real-time
- Each segment shows timestamp
- Segments appear within 3-5 seconds of audio
- Word count increments
- Segment count increments

**Pass Criteria:**
- [ ] Transcript appears
- [ ] Timestamps are sequential
- [ ] Text matches audio content
- [ ] Stats update correctly

---

#### Test 1.4: Manual Recording Stop

**Steps:**
1. While recording, click "Stop Recording"
2. Wait for processing

**Expected:**
- Button shows "Stopping..."
- Processing completes within 5-10 seconds
- Alert popup shows summary:
  - Duration (e.g., "00:02:30")
  - Speaker count (e.g., "2")
  - Word count (e.g., "234")
- Recording indicator disappears
- Timer stops

**Pass Criteria:**
- [ ] Recording stops without errors
- [ ] Summary is accurate
- [ ] UI resets to ready state

---

### Test Suite 2: Automatic Detection

#### Test 2.1: Enable Auto-Detection

**Steps:**
1. Select a loopback device
2. Click "Disabled" button in "Automatic Meeting Detection" section

**Expected:**
- Button turns green "Enabled"
- Monitoring panel appears below
- Shows "🎧 Monitoring - Audio Level: -XX.X dB"
- WebSocket connects (check browser console)

**Pass Criteria:**
- [ ] Auto-detection enables without errors
- [ ] Monitoring status appears
- [ ] Audio level updates in real-time

---

#### Test 2.2: Auto-Calibration

**Steps:**
1. Enable auto-detection
2. Ensure room is quiet (normal ambient noise)
3. Click "Calibrate" button
4. Wait 5 seconds

**Expected:**
- Button shows loading state
- After 5 seconds, alert appears:
  - "Calibration complete!"
  - "New threshold: -XX.X dB"
- Audio level reading updates

**Pass Criteria:**
- [ ] Calibration completes
- [ ] Threshold is reasonable (-60 to -30 dB range)
- [ ] No errors

---

#### Test 2.3: Auto-Start Recording

**Steps:**
1. Enable auto-detection
2. Ensure no audio playing (silence)
3. Start playing audio with speech (YouTube, join Zoom call)
4. Wait 3-5 seconds

**Expected:**
- After 3 seconds of sustained audio, recording auto-starts
- Alert notification (optional): "Auto Meeting Started"
- Recording indicator appears
- Timer starts
- Live transcript begins

**Pass Criteria:**
- [ ] Recording auto-starts
- [ ] No manual intervention needed
- [ ] Timing is accurate (~3 seconds)

---

#### Test 2.4: Auto-Stop Recording

**Steps:**
1. While auto-recording, stop all audio
2. Wait 5 minutes (or adjust timeout for testing)

**Expected:**
- After 5 minutes of silence, recording auto-stops
- Alert appears: "Auto Recording Complete!"
- Shows summary (duration, speakers, words)
- Audio file saved
- Transcript saved to database

**Pass Criteria:**
- [ ] Recording auto-stops after timeout
- [ ] Summary is accurate
- [ ] Files saved correctly

---

#### Test 2.5: Disable Auto-Detection

**Steps:**
1. While monitoring (not recording), click "Enabled" button

**Expected:**
- Button turns gray "Disabled"
- Monitoring panel disappears
- WebSocket disconnects
- Audio level stops updating

**Pass Criteria:**
- [ ] Auto-detection disables cleanly
- [ ] No errors or warnings

---

### Test Suite 3: Real Meeting Tests

#### Test 3.1: Zoom Meeting

**Steps:**
1. Enable auto-detection (or manual mode)
2. Join a Zoom meeting
3. Let recording auto-start (or start manually)
4. Conduct normal meeting
5. Leave meeting
6. Wait for auto-stop (or stop manually)

**Expected:**
- Audio captured from Zoom
- Multiple speakers identified (SPEAKER_00, SPEAKER_01...)
- Transcript is accurate
- Audio file saved (~15-30MB per hour)

**Pass Criteria:**
- [ ] Zoom audio captured successfully
- [ ] Speaker diarization works
- [ ] Transcript quality is good
- [ ] File size is reasonable

---

#### Test 3.2: Microsoft Teams Meeting

**Steps:**
1. Repeat Test 3.1 with Teams
2. Verify same functionality

**Pass Criteria:**
- [ ] Teams audio captured
- [ ] All features work as expected

---

#### Test 3.3: Google Meet

**Steps:**
1. Repeat Test 3.1 with Google Meet (browser)
2. Verify same functionality

**Pass Criteria:**
- [ ] Meet audio captured
- [ ] All features work as expected

---

### Test Suite 4: Edge Cases

#### Test 4.1: No Loopback Device

**Steps:**
1. Disable Stereo Mix in Windows
2. Restart app
3. Navigate to Online Meeting tab

**Expected:**
- Error message appears:
  - "No loopback audio devices found"
  - Setup instructions displayed
- Device selector is empty
- Start Recording button is disabled

**Pass Criteria:**
- [ ] Graceful error handling
- [ ] Helpful instructions shown
- [ ] No crashes

---

#### Test 4.2: Short Audio Bursts (Notifications)

**Setup:** Enable auto-detection

**Steps:**
1. Play short notification sound (<3 seconds)
2. Observe behavior

**Expected:**
- Auto-detection does NOT trigger
- Monitoring shows audio level spike
- No recording starts

**Pass Criteria:**
- [ ] Short sounds ignored
- [ ] No false positives

---

#### Test 4.3: Background Music

**Setup:** Enable auto-detection

**Steps:**
1. Play instrumental music (no speech)
2. Adjust threshold if needed

**Expected:**
- If music is loud, may trigger recording
- If threshold is calibrated, should not trigger
- Depends on threshold setting

**Notes:**
- This is a known limitation
- User should mute music during meetings

---

#### Test 4.4: Manual Stop During Auto-Recording

**Steps:**
1. Auto-start recording (via detection)
2. Manually click "Stop Recording"

**Expected:**
- Recording stops immediately
- Summary appears
- Auto-detection continues monitoring
- Next meeting can still auto-start

**Pass Criteria:**
- [ ] Manual stop works during auto-recording
- [ ] No conflicts or errors

---

#### Test 4.5: Very Long Silence (>5 minutes)

**Steps:**
1. Auto-start recording
2. Let silence continue for 6+ minutes

**Expected:**
- Recording auto-stops after exactly 5 minutes
- Summary appears
- Monitoring continues

**Pass Criteria:**
- [ ] Timeout is accurate
- [ ] No resource leaks during long silence

---

### Test Suite 5: Data Persistence

#### Test 5.1: Database Storage

**Steps:**
1. Complete a recording session
2. Check database file: `transcriber.db`

**Verification:**
```bash
sqlite3 transcriber.db
SELECT * FROM meetings;
SELECT * FROM meeting_segments;
```

**Expected:**
- Meeting record exists with:
  - ID
  - Title (e.g., "Auto Meeting 2025-11-01 14:30")
  - Duration
  - Language
  - recording_type = "system_audio"
  - audio_path (file path)
  - audio_device (device name)
  - created_at (timestamp)
- Meeting segments exist with speaker labels and text

**Pass Criteria:**
- [ ] Database records created
- [ ] All fields populated correctly
- [ ] Segments are sequential

---

#### Test 5.2: Audio File Storage

**Steps:**
1. Complete a recording
2. Navigate to audio file location:
   - Windows: `C:\Users\{username}\Documents\Transcriber\meetings\`

**Expected:**
- Audio file exists with naming pattern:
  - `meeting_{id}_{timestamp}.webm` (or `.wav` if fallback)
- File size is reasonable (~15-30MB per hour)
- File is playable

**Pass Criteria:**
- [ ] File exists
- [ ] File size is correct
- [ ] File plays correctly

---

### Test Suite 6: Performance

#### Test 6.1: CPU Usage

**Steps:**
1. Enable auto-detection (monitoring mode)
2. Check Task Manager → CPU usage

**Expected:**
- Backend process: <5% CPU while monitoring
- Backend process: 15-30% CPU while recording

**Pass Criteria:**
- [ ] CPU usage is acceptable
- [ ] No CPU spikes or freezes

---

#### Test 6.2: Memory Usage

**Steps:**
1. Start recording
2. Record for 30 minutes
3. Check Task Manager → Memory usage

**Expected:**
- Backend process: ~500MB-1GB during recording
- No memory leaks (stable over time)

**Pass Criteria:**
- [ ] Memory usage is stable
- [ ] No continuous growth

---

#### Test 6.3: Transcription Latency

**Steps:**
1. Record audio with speech
2. Measure time from speaking to transcript appearing

**Expected:**
- Latency: <5 seconds
- Typically 3-4 seconds

**Pass Criteria:**
- [ ] Latency is acceptable for real-time use

---

### Test Suite 7: Internationalization

#### Test 7.1: Arabic UI

**Steps:**
1. Click language toggle button (top right)
2. Switch to Arabic

**Expected:**
- All UI text translates to Arabic
- Text direction changes to RTL
- Layout adjusts correctly
- "Online Meeting" tab label shows: "اجتماع عبر الإنترنت"

**Pass Criteria:**
- [ ] All text translates
- [ ] RTL layout works
- [ ] No text overflow or truncation

---

#### Test 7.2: Arabic Transcription

**Steps:**
1. Start recording
2. Play Arabic audio (YouTube, podcast)
3. Observe transcript

**Expected:**
- Arabic text appears in transcript
- Text direction is RTL
- Diacritics render correctly

**Pass Criteria:**
- [ ] Arabic transcription works
- [ ] Text is readable

---

## Bug Reporting Template

When reporting bugs, please include:

```markdown
## Bug Report

**Test Case:** [Test number and name]
**Date:** [YYYY-MM-DD]
**Tester:** [Your name]

### Environment
- OS: Windows XX
- Python: X.X.X
- Node: X.X.X
- Backend running: Yes/No
- Frontend running: Yes/No

### Steps to Reproduce
1. Step 1
2. Step 2
3. Step 3

### Expected Behavior
What should happen...

### Actual Behavior
What actually happened...

### Screenshots/Logs
[Attach screenshots or paste relevant logs]

### Console Output
[Backend console output]
[Frontend console output]

### Severity
- [ ] Critical (app crashes)
- [ ] Major (feature doesn't work)
- [ ] Minor (cosmetic issue)
```

---

## Test Results Checklist

### Manual Testing Completion

**Test Suite 1: Basic Functionality**
- [ ] 1.1 Device Detection
- [ ] 1.2 Manual Recording Start
- [ ] 1.3 Live Transcription
- [ ] 1.4 Manual Recording Stop

**Test Suite 2: Automatic Detection**
- [ ] 2.1 Enable Auto-Detection
- [ ] 2.2 Auto-Calibration
- [ ] 2.3 Auto-Start Recording
- [ ] 2.4 Auto-Stop Recording
- [ ] 2.5 Disable Auto-Detection

**Test Suite 3: Real Meeting Tests**
- [ ] 3.1 Zoom Meeting
- [ ] 3.2 Microsoft Teams
- [ ] 3.3 Google Meet

**Test Suite 4: Edge Cases**
- [ ] 4.1 No Loopback Device
- [ ] 4.2 Short Audio Bursts
- [ ] 4.3 Background Music
- [ ] 4.4 Manual Stop During Auto-Recording
- [ ] 4.5 Very Long Silence

**Test Suite 5: Data Persistence**
- [ ] 5.1 Database Storage
- [ ] 5.2 Audio File Storage

**Test Suite 6: Performance**
- [ ] 6.1 CPU Usage
- [ ] 6.2 Memory Usage
- [ ] 6.3 Transcription Latency

**Test Suite 7: Internationalization**
- [ ] 7.1 Arabic UI
- [ ] 7.2 Arabic Transcription

---

**Testing Started:** ___________
**Testing Completed:** ___________
**Tests Passed:** ___ / 27
**Tests Failed:** ___
**Blockers:** ___

---

## Known Issues (To Be Fixed)

1. **WebSocket reconnection** - If connection drops, doesn't auto-reconnect
2. **No meeting list UI** - Can't view past meetings in UI yet
3. **No audio playback** - Can't play back saved audio in UI yet
4. **Threshold not adjustable** - Must edit code to change threshold
5. **Timeout not adjustable** - Must edit code to change silence timeout

---

_This testing guide should be updated as new features are added or bugs are discovered._
