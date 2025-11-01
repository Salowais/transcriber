const { app, BrowserWindow, globalShortcut, Tray, Menu } = require('electron');
const path = require('path');

let mainWindow;
let tray;

// Hotkey for dictation (default: Ctrl+Shift+Space)
const DICTATION_HOTKEY = 'CommandOrControl+Shift+Space';

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
    icon: path.join(__dirname, '../public/icon.png'),
  });

  // Load app
  if (process.env.NODE_ENV === 'development') {
    mainWindow.loadURL('http://localhost:5173');
    mainWindow.webContents.openDevTools();
  } else {
    mainWindow.loadFile(path.join(__dirname, '../dist/index.html'));
  }

  // Handle window close (minimize to tray instead)
  mainWindow.on('close', (event) => {
    if (!app.isQuitting) {
      event.preventDefault();
      mainWindow.hide();
    }
  });
}

function createTray() {
  tray = new Tray(path.join(__dirname, '../public/icon.png'));

  const contextMenu = Menu.buildFromTemplate([
    {
      label: 'Show App',
      click: () => {
        mainWindow.show();
      },
    },
    {
      label: 'Start Dictation (Ctrl+Shift+Space)',
      click: () => {
        // Trigger dictation
        mainWindow.webContents.send('start-dictation');
      },
    },
    { type: 'separator' },
    {
      label: 'Quit',
      click: () => {
        app.isQuitting = true;
        app.quit();
      },
    },
  ]);

  tray.setToolTip('Transcriber');
  tray.setContextMenu(contextMenu);

  tray.on('click', () => {
    mainWindow.show();
  });
}

function registerGlobalShortcuts() {
  // Register dictation hotkey
  const registered = globalShortcut.register(DICTATION_HOTKEY, () => {
    console.log('Dictation hotkey pressed');
    mainWindow.webContents.send('start-dictation');
  });

  if (!registered) {
    console.error('Failed to register global shortcut');
  }
}

// App lifecycle
app.whenReady().then(() => {
  createWindow();
  createTray();
  registerGlobalShortcuts();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('will-quit', () => {
  // Unregister all shortcuts
  globalShortcut.unregisterAll();
});

// IPC handlers (for communication with renderer)
const { ipcMain } = require('electron');

// Start audio recording
ipcMain.on('start-recording', (event) => {
  console.log('Starting audio recording...');
  // Audio recording logic will be implemented
  event.reply('recording-started');
});

// Stop audio recording
ipcMain.on('stop-recording', (event, audioData) => {
  console.log('Stopping audio recording...');
  // Send audio to backend for transcription
  event.reply('recording-stopped');
});

// Get active window name (for context-aware AI editing)
ipcMain.handle('get-active-window', async () => {
  // Platform-specific implementation
  if (process.platform === 'win32') {
    const activeWin = require('active-win');
    try {
      const window = await activeWin();
      return window ? window.title : null;
    } catch (err) {
      console.error('Failed to get active window:', err);
      return null;
    }
  }
  return null;
});
