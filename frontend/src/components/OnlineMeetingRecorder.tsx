import { useState, useEffect, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { Mic, Square, Radio, Loader2 } from 'lucide-react'

interface AudioDevice {
  id: number
  name: string
  channels: number
  samplerate: number
}

interface TranscriptSegment {
  text: string
  timestamp: number
  confidence: number
}

const OnlineMeetingRecorder = () => {
  const { t } = useTranslation()

  // State
  const [devices, setDevices] = useState<AudioDevice[]>([])
  const [selectedDevice, setSelectedDevice] = useState<number | null>(null)
  const [recording, setRecording] = useState(false)
  const [loading, setLoading] = useState(false)
  const [meetingId, setMeetingId] = useState<number | null>(null)
  const [transcript, setTranscript] = useState<TranscriptSegment[]>([])
  const [duration, setDuration] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [autoRecordEnabled, setAutoRecordEnabled] = useState(false)
  const [isMonitoring, setIsMonitoring] = useState(false)
  const [audioLevel, setAudioLevel] = useState(0)

  const wsRef = useRef<WebSocket | null>(null)
  const timerRef = useRef<NodeJS.Timeout | null>(null)

  // Fetch available loopback devices on mount
  useEffect(() => {
    fetchDevices()
  }, [])

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (wsRef.current) {
        wsRef.current.close()
      }
      if (timerRef.current) {
        clearInterval(timerRef.current)
      }
    }
  }, [])

  const fetchDevices = async () => {
    try {
      setLoading(true)
      const response = await fetch('http://localhost:8000/online-meeting/devices')
      const data = await response.json()

      if (data.devices && data.devices.length > 0) {
        setDevices(data.devices)
        // Auto-select if only one device
        if (data.devices.length === 1) {
          setSelectedDevice(data.devices[0].id)
        }
        setError(null)
      } else {
        setError('No loopback audio devices found. Please enable Stereo Mix in Windows Sound settings.')
      }
    } catch (err) {
      setError('Failed to fetch audio devices. Is the backend running?')
      console.error('Error fetching devices:', err)
    } finally {
      setLoading(false)
    }
  }

  const startRecording = async () => {
    if (selectedDevice === null) {
      setError('Please select an audio device')
      return
    }

    try {
      setLoading(true)
      setError(null)

      // Start recording on backend
      const response = await fetch('http://localhost:8000/online-meeting/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          device_id: selectedDevice,
          title: `Online Meeting ${new Date().toLocaleString()}`,
          language: null // Auto-detect
        })
      })

      if (!response.ok) {
        throw new Error('Failed to start recording')
      }

      const data = await response.json()
      setMeetingId(data.meeting_id)
      setRecording(true)
      setTranscript([])
      setDuration(0)

      // Connect WebSocket for live transcript
      connectWebSocket(data.meeting_id)

      // Start duration timer
      timerRef.current = setInterval(() => {
        setDuration(prev => prev + 1)
      }, 1000)

    } catch (err) {
      setError('Failed to start recording. Please check the backend.')
      console.error('Error starting recording:', err)
    } finally {
      setLoading(false)
    }
  }

  const stopRecording = async () => {
    try {
      setLoading(true)

      // Stop recording on backend
      const response = await fetch('http://localhost:8000/online-meeting/stop', {
        method: 'POST'
      })

      if (!response.ok) {
        throw new Error('Failed to stop recording')
      }

      const summary = await response.json()

      // Close WebSocket
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }

      // Stop timer
      if (timerRef.current) {
        clearInterval(timerRef.current)
        timerRef.current = null
      }

      setRecording(false)

      // Show summary notification
      alert(`Meeting Recording Complete!\n\nDuration: ${formatDuration(summary.duration_seconds)}\nSpeakers: ${summary.speaker_count}\nWords: ${summary.word_count}`)

    } catch (err) {
      setError('Failed to stop recording')
      console.error('Error stopping recording:', err)
    } finally {
      setLoading(false)
    }
  }

  const connectWebSocket = (meetingId: number) => {
    const ws = new WebSocket(`ws://localhost:8000/ws/online-meeting/${meetingId}`)

    ws.onopen = () => {
      console.log('WebSocket connected')
    }

    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data)

        if (message.type === 'transcript_segment' && message.text) {
          setTranscript(prev => [...prev, {
            text: message.text,
            timestamp: message.timestamp || Date.now() / 1000,
            confidence: message.confidence || 0
          }])
        } else if (message.type === 'monitoring_status') {
          setAudioLevel(message.average_db)
        } else if (message.type === 'auto_recording_started') {
          setRecording(true)
          setMeetingId(message.meeting_id)
          setTranscript([])
          setDuration(0)
          timerRef.current = setInterval(() => setDuration(prev => prev + 1), 1000)
        } else if (message.type === 'auto_recording_stopped') {
          setRecording(false)
          if (timerRef.current) {
            clearInterval(timerRef.current)
            timerRef.current = null
          }
          alert(`Auto Recording Complete!\n\nDuration: ${formatDuration(message.summary.duration_seconds)}\nSpeakers: ${message.summary.speaker_count}\nWords: ${message.summary.word_count}`)
        }
      } catch (err) {
        console.error('WebSocket message error:', err)
      }
    }

    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }

    ws.onclose = () => {
      console.log('WebSocket disconnected')
    }

    wsRef.current = ws
  }

  const toggleAutoRecord = async () => {
    try {
      if (!autoRecordEnabled) {
        // Enable auto-recording
        if (selectedDevice === null) {
          setError('Please select an audio device')
          return
        }

        const response = await fetch('http://localhost:8000/online-meeting/auto-record/enable', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            device_id: selectedDevice,
            threshold_db: -40.0,
            silence_timeout: 300
          })
        })

        if (!response.ok) throw new Error('Failed to enable auto-recording')

        setAutoRecordEnabled(true)
        setIsMonitoring(true)

        // Connect WebSocket for monitoring status
        connectWebSocket(-1) // -1 for monitoring mode

      } else {
        // Disable auto-recording
        const response = await fetch('http://localhost:8000/online-meeting/auto-record/disable', {
          method: 'POST'
        })

        if (!response.ok) throw new Error('Failed to disable auto-recording')

        setAutoRecordEnabled(false)
        setIsMonitoring(false)

        if (wsRef.current) {
          wsRef.current.close()
          wsRef.current = null
        }
      }
    } catch (err) {
      setError('Failed to toggle auto-recording')
      console.error('Auto-recording error:', err)
    }
  }

  const calibrateThreshold = async () => {
    try {
      setLoading(true)
      const response = await fetch('http://localhost:8000/online-meeting/auto-record/calibrate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ duration: 5 })
      })

      const result = await response.json()
      if (result.status === 'calibrated') {
        alert(`Calibration complete!\nNew threshold: ${result.threshold_db.toFixed(1)} dB`)
      } else {
        alert('Calibration failed. Please try again.')
      }
    } catch (err) {
      setError('Calibration failed')
      console.error('Calibration error:', err)
    } finally {
      setLoading(false)
    }
  }

  const formatDuration = (seconds: number): string => {
    const hrs = Math.floor(seconds / 3600)
    const mins = Math.floor((seconds % 3600) / 60)
    const secs = seconds % 60

    if (hrs > 0) {
      return `${hrs}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
    }
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }

  return (
    <div className="max-w-6xl mx-auto py-8 px-6">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          {t('onlineMeeting.title')}
        </h2>
        <p className="text-gray-600 dark:text-gray-400">
          {t('onlineMeeting.description')}
        </p>
      </div>

      {/* Error Message */}
      {error && (
        <div className="mb-6 p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
          <p className="text-red-800 dark:text-red-200">{error}</p>
          {error.includes('Stereo Mix') && (
            <div className="mt-2 text-sm text-red-700 dark:text-red-300">
              <p className="font-semibold">Windows Setup:</p>
              <ol className="list-decimal ml-5 mt-1">
                <li>Right-click speaker icon → "Sounds"</li>
                <li>Go to "Recording" tab</li>
                <li>Right-click → "Show Disabled Devices"</li>
                <li>Enable "Stereo Mix"</li>
              </ol>
            </div>
          )}
        </div>
      )}

      {/* Auto-Record Toggle */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-6 mb-6">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              {t('onlineMeeting.autoRecord')}
            </h3>
            <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
              {t('onlineMeeting.autoRecordDescription')}
            </p>
          </div>

          <button
            onClick={toggleAutoRecord}
            disabled={!selectedDevice || loading}
            className={`px-6 py-3 rounded-lg font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
              autoRecordEnabled
                ? 'bg-green-600 text-white hover:bg-green-700'
                : 'bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white hover:bg-gray-300 dark:hover:bg-gray-600'
            }`}
          >
            {autoRecordEnabled ? t('onlineMeeting.enabled') : t('onlineMeeting.disabled')}
          </button>
        </div>

        {isMonitoring && (
          <div className="mt-4 p-4 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg">
            <div className="flex items-center justify-between">
              <span className="text-sm text-blue-900 dark:text-blue-200">
                🎧 {t('onlineMeeting.monitoring')} - Audio Level: {audioLevel.toFixed(1)} dB
              </span>
              <button
                onClick={calibrateThreshold}
                disabled={loading}
                className="text-sm px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700"
              >
                {t('onlineMeeting.calibrate')}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Recording Controls */}
      {!recording ? (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-6 mb-6">
          <h3 className="text-lg font-semibold mb-4 text-gray-900 dark:text-white">
            {autoRecordEnabled ? t('onlineMeeting.manualOverride') : t('onlineMeeting.setup')}
          </h3>

          {/* Device Selector */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              {t('onlineMeeting.selectDevice')}
            </label>
            <select
              value={selectedDevice || ''}
              onChange={(e) => setSelectedDevice(Number(e.target.value))}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              disabled={loading || devices.length === 0}
            >
              <option value="">Select audio source...</option>
              {devices.map(device => (
                <option key={device.id} value={device.id}>
                  {device.name} ({device.channels}ch, {device.samplerate}Hz)
                </option>
              ))}
            </select>
          </div>

          {/* Start Button */}
          <button
            onClick={startRecording}
            disabled={!selectedDevice || loading}
            className="w-full px-6 py-3 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            {loading ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                Starting...
              </>
            ) : (
              <>
                <Radio className="w-5 h-5" />
                {t('onlineMeeting.startRecording')}
              </>
            )}
          </button>

          {devices.length === 0 && !loading && (
            <button
              onClick={fetchDevices}
              className="w-full mt-3 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
            >
              Refresh Devices
            </button>
          )}
        </div>
      ) : (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-6 mb-6">
          {/* Recording Indicator */}
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-red-600 rounded-full animate-pulse" />
                <span className="text-red-600 font-semibold">
                  {t('onlineMeeting.recording')}
                </span>
              </div>
              <span className="text-2xl font-mono text-gray-900 dark:text-white">
                {formatDuration(duration)}
              </span>
            </div>

            <button
              onClick={stopRecording}
              disabled={loading}
              className="px-6 py-3 bg-gray-900 dark:bg-gray-700 text-white rounded-lg hover:bg-gray-800 dark:hover:bg-gray-600 transition-colors font-medium flex items-center gap-2 disabled:opacity-50"
            >
              {loading ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Stopping...
                </>
              ) : (
                <>
                  <Square className="w-5 h-5" />
                  {t('onlineMeeting.stopRecording')}
                </>
              )}
            </button>
          </div>

          {/* Live Transcript */}
          <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-4 bg-gray-50 dark:bg-gray-900 max-h-96 overflow-y-auto">
            <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">
              {t('onlineMeeting.liveTranscript')}
            </h4>

            {transcript.length === 0 ? (
              <p className="text-gray-500 dark:text-gray-400 text-sm italic">
                {t('onlineMeeting.waitingForAudio')}
              </p>
            ) : (
              <div className="space-y-2">
                {transcript.map((segment, idx) => (
                  <div key={idx} className="text-gray-800 dark:text-gray-200">
                    <span className="text-xs text-gray-500 dark:text-gray-400 mr-2">
                      {new Date(segment.timestamp * 1000).toLocaleTimeString()}
                    </span>
                    {segment.text}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Stats */}
          <div className="mt-4 grid grid-cols-2 gap-4 text-center">
            <div className="p-3 bg-gray-100 dark:bg-gray-700 rounded-lg">
              <div className="text-2xl font-bold text-gray-900 dark:text-white">
                {transcript.reduce((sum, seg) => sum + seg.text.split(' ').length, 0)}
              </div>
              <div className="text-sm text-gray-600 dark:text-gray-400">
                {t('onlineMeeting.words')}
              </div>
            </div>
            <div className="p-3 bg-gray-100 dark:bg-gray-700 rounded-lg">
              <div className="text-2xl font-bold text-gray-900 dark:text-white">
                {transcript.length}
              </div>
              <div className="text-sm text-gray-600 dark:text-gray-400">
                {t('onlineMeeting.segments')}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Info Box */}
      <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
        <h4 className="font-semibold text-blue-900 dark:text-blue-200 mb-2">
          {t('onlineMeeting.infoTitle')}
        </h4>
        <ul className="text-sm text-blue-800 dark:text-blue-300 space-y-1">
          <li>• {t('onlineMeeting.info1')}</li>
          <li>• {t('onlineMeeting.info2')}</li>
          <li>• {t('onlineMeeting.info3')}</li>
        </ul>
      </div>
    </div>
  )
}

export default OnlineMeetingRecorder
