const { contextBridge, ipcRenderer } = require('electron');

// Expose protected methods to renderer process
contextBridge.exposeInMainWorld('electronAPI', {
  // Dictation
  onStartDictation: (callback) => {
    ipcRenderer.on('start-dictation', callback);
  },

  startRecording: () => {
    ipcRenderer.send('start-recording');
  },

  stopRecording: (audioData) => {
    ipcRenderer.send('stop-recording', audioData);
  },

  onRecordingStarted: (callback) => {
    ipcRenderer.on('recording-started', callback);
  },

  onRecordingStopped: (callback) => {
    ipcRenderer.on('recording-stopped', callback);
  },

  // Get active window for context-aware editing
  getActiveWindow: () => {
    return ipcRenderer.invoke('get-active-window');
  },
});
