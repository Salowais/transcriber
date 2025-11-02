# Dictation Mode - Quick Start Guide

## For Frontend Developers

This guide shows how to integrate the dictation WebSocket API into the frontend.

## Installation

No additional dependencies needed - everything is already in `requirements.txt`.

## Starting the Backend

```bash
cd backend
python main.py
```

Backend will start on `http://localhost:8000`

## API Usage

### 1. List Available Microphones

```javascript
async function getMicrophones() {
  const response = await fetch('http://localhost:8000/dictation/microphones');
  const data = await response.json();

  console.log('Available microphones:', data.microphones);
  console.log('Default microphone:', data.default);

  return data;
}
```

### 2. WebSocket Push-to-Talk

```javascript
class DictationClient {
  constructor() {
    this.ws = null;
    this.isRecording = false;
  }

  connect() {
    this.ws = new WebSocket('ws://localhost:8000/ws/dictation');

    this.ws.onopen = () => {
      console.log('Connected to dictation service');
    };

    this.ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      this.handleMessage(data);
    };

    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    this.ws.onclose = () => {
      console.log('Disconnected from dictation service');
    };
  }

  handleMessage(data) {
    switch (data.type) {
      case 'status':
        console.log(`Status: ${data.message}`);
        console.log(`Recording: ${data.recording}`);
        console.log(`Duration: ${data.duration}s`);
        break;

      case 'result':
        console.log('Transcription result:');
        console.log(`  Text: ${data.text}`);
        console.log(`  Language: ${data.language}`);
        console.log(`  Confidence: ${data.confidence}`);
        console.log(`  Processing time: ${data.processing_time_ms}ms`);

        // Insert text into active window
        this.insertText(data.text);
        break;

      case 'error':
        console.error(`Error: ${data.message}`);
        break;
    }
  }

  startRecording(deviceId = null) {
    if (this.isRecording) return;

    this.ws.send(JSON.stringify({
      action: 'start',
      device_id: deviceId
    }));

    this.isRecording = true;
  }

  stopRecording(options = {}) {
    if (!this.isRecording) return;

    this.ws.send(JSON.stringify({
      action: 'stop',
      language: options.language || null,
      enable_ai_editing: options.enableAiEditing || false,
      context: options.context || null
    }));

    this.isRecording = false;
  }

  cancelRecording() {
    if (!this.isRecording) return;

    this.ws.send(JSON.stringify({
      action: 'cancel'
    }));

    this.isRecording = false;
  }

  insertText(text) {
    // Frontend implementation to insert text
    // This will be handled by Electron main process
    console.log('Insert text:', text);
  }
}
```

### 3. Hotkey Integration Example

```javascript
// Initialize client
const dictation = new DictationClient();
dictation.connect();

// Register hotkey (example: Ctrl+Shift+Space)
document.addEventListener('keydown', (e) => {
  if (e.ctrlKey && e.shiftKey && e.code === 'Space') {
    e.preventDefault();

    if (!dictation.isRecording) {
      // Start recording
      dictation.startRecording();
      showRecordingIndicator();
    }
  }
});

document.addEventListener('keyup', (e) => {
  if (e.code === 'Space' && dictation.isRecording) {
    e.preventDefault();

    // Stop recording and transcribe
    const activeWindow = getActiveWindow(); // From Electron
    dictation.stopRecording({
      language: null,          // Auto-detect
      enableAiEditing: true,   // Apply AI tone adjustment
      context: activeWindow    // e.g., "Gmail", "Slack"
    });

    hideRecordingIndicator();
  }
});
```

## Complete Example

```javascript
// main.js (Electron)
const { app, globalShortcut, BrowserWindow } = require('electron');

let mainWindow;
let dictation;

app.whenReady().then(() => {
  mainWindow = new BrowserWindow({
    width: 800,
    height: 600,
    webPreferences: {
      nodeIntegration: true
    }
  });

  // Initialize dictation
  dictation = new DictationClient();
  dictation.connect();

  // Register global hotkey (Ctrl+Shift+Space)
  globalShortcut.register('CommandOrControl+Shift+Space', () => {
    if (!dictation.isRecording) {
      dictation.startRecording();
      mainWindow.webContents.send('recording-started');
    }
  });

  // Release hotkey -> stop recording
  globalShortcut.register('CommandOrControl+Shift+Space', () => {
    if (dictation.isRecording) {
      const activeWindow = getActiveWindowName();
      dictation.stopRecording({
        enableAiEditing: true,
        context: activeWindow
      });
      mainWindow.webContents.send('recording-stopped');
    }
  });
});

function getActiveWindowName() {
  // Platform-specific implementation
  // Returns name of currently active window
  return 'Gmail'; // Example
}
```

## TypeScript Types

```typescript
interface Microphone {
  id: number;
  name: string;
  channels: number;
  samplerate: number;
  is_default: boolean;
}

interface MicrophoneListResponse {
  microphones: Microphone[];
  default: Microphone | null;
}

interface StatusMessage {
  type: 'status';
  message: string;
  recording: boolean;
  duration: number;
}

interface ResultMessage {
  type: 'result';
  text: string;
  language: string;
  confidence: number;
  processing_time_ms: number;
}

interface ErrorMessage {
  type: 'error';
  message: string;
}

type WebSocketMessage = StatusMessage | ResultMessage | ErrorMessage;

interface DictationOptions {
  language?: string | null;
  enableAiEditing?: boolean;
  context?: string | null;
}
```

## Testing

### Test WebSocket Connection

```javascript
// test_connection.js
const WebSocket = require('ws');

const ws = new WebSocket('ws://localhost:8000/ws/dictation');

ws.on('open', () => {
  console.log('Connected!');

  // Start recording
  ws.send(JSON.stringify({ action: 'start' }));

  // Stop after 3 seconds
  setTimeout(() => {
    ws.send(JSON.stringify({ action: 'stop' }));
  }, 3000);
});

ws.on('message', (data) => {
  console.log('Received:', JSON.parse(data));
});

ws.on('close', () => {
  console.log('Disconnected');
});
```

Run:
```bash
node test_connection.js
```

## Error Handling

```javascript
class DictationClient {
  // ... previous code ...

  handleError(errorMessage) {
    console.error('Dictation error:', errorMessage);

    // Show user notification
    showNotification('Dictation Error', errorMessage);

    // Reset state
    this.isRecording = false;
  }

  async reconnect() {
    if (this.ws) {
      this.ws.close();
    }

    // Wait a bit before reconnecting
    await new Promise(resolve => setTimeout(resolve, 1000));

    this.connect();
  }
}
```

## UI Components

### Recording Indicator

```javascript
function showRecordingIndicator() {
  const indicator = document.createElement('div');
  indicator.id = 'recording-indicator';
  indicator.innerHTML = `
    <div class="pulse-dot"></div>
    <span>Recording...</span>
  `;
  document.body.appendChild(indicator);
}

function hideRecordingIndicator() {
  const indicator = document.getElementById('recording-indicator');
  if (indicator) {
    indicator.remove();
  }
}
```

```css
#recording-indicator {
  position: fixed;
  top: 20px;
  right: 20px;
  background: rgba(255, 0, 0, 0.9);
  color: white;
  padding: 10px 20px;
  border-radius: 20px;
  display: flex;
  align-items: center;
  gap: 10px;
  z-index: 9999;
}

.pulse-dot {
  width: 12px;
  height: 12px;
  background: white;
  border-radius: 50%;
  animation: pulse 1s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}
```

## Best Practices

1. **Always Clean Up WebSocket:**
   ```javascript
   window.addEventListener('beforeunload', () => {
     if (dictation.ws) {
       dictation.ws.close();
     }
   });
   ```

2. **Handle Connection Loss:**
   ```javascript
   ws.onclose = () => {
     console.log('Connection lost, reconnecting...');
     setTimeout(() => dictation.reconnect(), 1000);
   };
   ```

3. **Debounce Hotkey:**
   ```javascript
   let lastKeyPress = 0;
   const DEBOUNCE_MS = 100;

   document.addEventListener('keydown', (e) => {
     const now = Date.now();
     if (now - lastKeyPress < DEBOUNCE_MS) return;
     lastKeyPress = now;

     // Handle hotkey
   });
   ```

4. **Show Processing State:**
   ```javascript
   handleMessage(data) {
     if (data.type === 'status' && data.message === 'Processing audio...') {
       showProcessingSpinner();
     }
     if (data.type === 'result') {
       hideProcessingSpinner();
     }
   }
   ```

## Troubleshooting

### Backend Not Running
```
Error: WebSocket connection failed
```
**Solution:** Start backend with `cd backend && python main.py`

### No Microphones Found
```
{ "microphones": [], "default": null }
```
**Solution:**
- Check system microphone permissions
- Verify microphone is enabled in system settings
- Restart backend

### Transcription Fails
```
{ "type": "error", "message": "Failed to transcribe: ..." }
```
**Solution:**
- Check backend logs
- Verify audio was recorded (check duration > 0)
- Ensure Whisper model is loaded

## Next Steps

1. Implement hotkey registration in Electron main process
2. Add UI for microphone selection
3. Add recording indicator overlay
4. Implement text insertion logic
5. Add settings for AI editing preferences
6. Implement error notifications

## Support

For issues or questions:
1. Check backend logs: `backend/logs/`
2. Run tests: `python tests/test_dictation_websocket.py`
3. Verify microphones: `python tests/test_microphone_capture.py`
