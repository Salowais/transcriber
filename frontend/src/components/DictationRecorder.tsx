import { useState, useEffect, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { Mic, Copy, Send, Loader2, Sparkles } from 'lucide-react'

interface DictationMessage {
  type: 'start' | 'stop' | 'transcript' | 'error' | 'processing'
  text?: string
  error?: string
}

const DictationRecorder = () => {
  const { t } = useTranslation()

  // State
  const [isRecording, setIsRecording] = useState(false)
  const [isPushToTalk, setIsPushToTalk] = useState(true)
  const [transcribedText, setTranscribedText] = useState('')
  const [isProcessing, setIsProcessing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [aiToneEnabled, setAiToneEnabled] = useState(false)
  const [context, setContext] = useState('')
  const [audioLevel, setAudioLevel] = useState(0)
  const [copied, setCopied] = useState(false)

  // Refs
  const wsRef = useRef<WebSocket | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const animationFrameRef = useRef<number | null>(null)

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (wsRef.current) {
        wsRef.current.close()
      }
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
        mediaRecorderRef.current.stop()
      }
      if (audioContextRef.current) {
        audioContextRef.current.close()
      }
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current)
      }
    }
  }, [])

  // Keyboard event handler for push-to-talk
  useEffect(() => {
    if (!isPushToTalk) return

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.code === 'Space' && !isRecording && e.ctrlKey && e.shiftKey) {
        e.preventDefault()
        startRecording()
      }
    }

    const handleKeyUp = (e: KeyboardEvent) => {
      if (e.code === 'Space' && isRecording) {
        e.preventDefault()
        stopRecording()
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    window.addEventListener('keyup', handleKeyUp)

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
      window.removeEventListener('keyup', handleKeyUp)
    }
  }, [isPushToTalk, isRecording])

  const connectWebSocket = () => {
    const ws = new WebSocket('ws://localhost:8000/ws/dictation')

    ws.onopen = () => {
      console.log('WebSocket connected')
      setError(null)
    }

    ws.onmessage = (event) => {
      try {
        const message: DictationMessage = JSON.parse(event.data)

        if (message.type === 'transcript' && message.text) {
          setTranscribedText(message.text)
          setIsProcessing(false)
        } else if (message.type === 'processing') {
          setIsProcessing(true)
        } else if (message.type === 'error' && message.error) {
          setError(message.error)
          setIsProcessing(false)
        }
      } catch (err) {
        console.error('WebSocket message error:', err)
      }
    }

    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
      setError('Connection error. Please check if the backend is running.')
    }

    ws.onclose = () => {
      console.log('WebSocket disconnected')
    }

    wsRef.current = ws
  }

  const setupAudioLevelMonitoring = async (stream: MediaStream) => {
    try {
      const audioContext = new AudioContext()
      const analyser = audioContext.createAnalyser()
      const microphone = audioContext.createMediaStreamSource(stream)

      analyser.fftSize = 256
      analyser.smoothingTimeConstant = 0.8
      microphone.connect(analyser)

      audioContextRef.current = audioContext
      analyserRef.current = analyser

      const dataArray = new Uint8Array(analyser.frequencyBinCount)

      const updateLevel = () => {
        if (analyserRef.current) {
          analyserRef.current.getByteFrequencyData(dataArray)
          const average = dataArray.reduce((a, b) => a + b) / dataArray.length
          setAudioLevel(Math.min(100, (average / 255) * 100))
          animationFrameRef.current = requestAnimationFrame(updateLevel)
        }
      }

      updateLevel()
    } catch (err) {
      console.error('Error setting up audio monitoring:', err)
    }
  }

  const startRecording = async () => {
    try {
      setError(null)
      setIsRecording(true)
      setTranscribedText('')
      setIsProcessing(false)

      // Request microphone access
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })

      // Setup audio level monitoring
      setupAudioLevelMonitoring(stream)

      // Connect WebSocket
      connectWebSocket()

      // Wait for WebSocket to be ready
      await new Promise((resolve) => {
        const checkConnection = setInterval(() => {
          if (wsRef.current?.readyState === WebSocket.OPEN) {
            clearInterval(checkConnection)
            resolve(true)
          }
        }, 100)
      })

      // Send start message with context if AI tone adjustment is enabled
      wsRef.current?.send(JSON.stringify({
        type: 'start',
        ai_tone_enabled: aiToneEnabled,
        context: aiToneEnabled ? context : undefined
      }))

      // Setup MediaRecorder to send audio chunks
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: 'audio/webm;codecs=opus'
      })

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0 && wsRef.current?.readyState === WebSocket.OPEN) {
          // Convert blob to base64 and send
          const reader = new FileReader()
          reader.onloadend = () => {
            const base64 = reader.result as string
            wsRef.current?.send(JSON.stringify({
              type: 'audio_chunk',
              data: base64.split(',')[1]
            }))
          }
          reader.readAsDataURL(event.data)
        }
      }

      mediaRecorder.start(100) // Send chunks every 100ms
      mediaRecorderRef.current = mediaRecorder

    } catch (err) {
      console.error('Error starting recording:', err)
      setError('Failed to access microphone. Please check permissions.')
      setIsRecording(false)
    }
  }

  const stopRecording = () => {
    setIsRecording(false)
    setIsProcessing(true)

    // Stop media recorder
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop()
      mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop())
    }

    // Stop audio level monitoring
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current)
    }
    if (audioContextRef.current) {
      audioContextRef.current.close()
    }

    setAudioLevel(0)

    // Send stop message
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'stop' }))
    }
  }

  const toggleRecording = () => {
    if (isRecording) {
      stopRecording()
    } else {
      startRecording()
    }
  }

  const copyToClipboard = async () => {
    try {
      await navigator.clipboard.writeText(transcribedText)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch (err) {
      console.error('Failed to copy:', err)
      setError('Failed to copy to clipboard')
    }
  }

  const clearTranscript = () => {
    setTranscribedText('')
    setError(null)
  }

  return (
    <div className="max-w-4xl mx-auto py-12 px-6">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="inline-flex items-center justify-center w-24 h-24 bg-primary-100 dark:bg-primary-900/20 rounded-full mb-6 relative">
          {isRecording && (
            <div className="absolute inset-0 bg-primary-600 rounded-full animate-ping opacity-20" />
          )}
          <Mic className={`w-12 h-12 ${isRecording ? 'text-red-600 animate-pulse' : 'text-primary-600'}`} />
        </div>

        <h2 className="text-3xl font-bold text-gray-900 dark:text-white mb-4">
          {t('dictation.title')}
        </h2>

        <p className="text-lg text-gray-600 dark:text-gray-400">
          {t('dictation.description')}
        </p>
      </div>

      {/* Error Message */}
      {error && (
        <div className="mb-6 p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
          <p className="text-red-800 dark:text-red-200">{error}</p>
        </div>
      )}

      {/* Recording Mode Toggle */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-6 mb-6">
        <div className="flex items-center justify-between mb-4">
          <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
            {t('dictation.recordingMode')}
          </label>
          <div className="flex gap-2">
            <button
              onClick={() => setIsPushToTalk(true)}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                isPushToTalk
                  ? 'bg-primary-600 text-white'
                  : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300'
              }`}
            >
              {t('dictation.pushToTalk')}
            </button>
            <button
              onClick={() => setIsPushToTalk(false)}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                !isPushToTalk
                  ? 'bg-primary-600 text-white'
                  : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300'
              }`}
            >
              {t('dictation.clickToRecord')}
            </button>
          </div>
        </div>

        {/* AI Tone Adjustment */}
        <div className="flex items-center gap-3 mb-4">
          <input
            type="checkbox"
            id="aiTone"
            checked={aiToneEnabled}
            onChange={(e) => setAiToneEnabled(e.target.checked)}
            className="w-4 h-4 text-primary-600 rounded focus:ring-2 focus:ring-primary-500"
          />
          <label htmlFor="aiTone" className="flex items-center gap-2 text-sm font-medium text-gray-700 dark:text-gray-300">
            <Sparkles className="w-4 h-4" />
            {t('dictation.aiToneAdjustment')}
          </label>
        </div>

        {/* Context Input */}
        {aiToneEnabled && (
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              {t('dictation.context')}
            </label>
            <input
              type="text"
              value={context}
              onChange={(e) => setContext(e.target.value)}
              placeholder={t('dictation.contextPlaceholder')}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
          </div>
        )}

        {/* Recording Button */}
        <div className="flex flex-col items-center gap-4">
          {isPushToTalk ? (
            <div className="text-center">
              <div className="text-sm text-gray-600 dark:text-gray-400 mb-3">
                {t('dictation.pushToTalkHint')}
              </div>
              <div className="inline-flex items-center gap-2 px-4 py-2 bg-gray-100 dark:bg-gray-700 rounded-lg">
                <kbd className="px-2 py-1 bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded text-sm font-mono">
                  Ctrl
                </kbd>
                <span className="text-gray-600 dark:text-gray-400">+</span>
                <kbd className="px-2 py-1 bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded text-sm font-mono">
                  Shift
                </kbd>
                <span className="text-gray-600 dark:text-gray-400">+</span>
                <kbd className="px-2 py-1 bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded text-sm font-mono">
                  Space
                </kbd>
              </div>
            </div>
          ) : (
            <button
              onClick={toggleRecording}
              disabled={isProcessing}
              className={`w-full px-8 py-4 rounded-lg font-medium text-lg transition-all transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none flex items-center justify-center gap-3 ${
                isRecording
                  ? 'bg-red-600 text-white hover:bg-red-700'
                  : 'bg-primary-600 text-white hover:bg-primary-700'
              }`}
              aria-label={isRecording ? t('dictation.stopRecording') : t('dictation.startRecording')}
            >
              {isRecording ? (
                <>
                  <div className="w-4 h-4 bg-white rounded-sm" />
                  {t('dictation.recording')}
                </>
              ) : (
                <>
                  <Mic className="w-6 h-6" />
                  {t('dictation.startRecording')}
                </>
              )}
            </button>
          )}

          {/* Audio Level Meter */}
          {isRecording && (
            <div className="w-full">
              <div className="flex items-center gap-3 mb-2">
                <span className="text-sm text-gray-600 dark:text-gray-400 whitespace-nowrap">
                  {t('dictation.audioLevel')}
                </span>
                <div className="flex-1 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-green-500 via-yellow-500 to-red-500 transition-all duration-100"
                    style={{ width: `${audioLevel}%` }}
                  />
                </div>
                <span className="text-sm font-mono text-gray-600 dark:text-gray-400 w-12 text-right">
                  {Math.round(audioLevel)}%
                </span>
              </div>
            </div>
          )}

          {/* Recording Status */}
          {isRecording && (
            <div className="flex items-center gap-2 text-red-600">
              <div className="w-3 h-3 bg-red-600 rounded-full animate-pulse" />
              <span className="font-semibold">{t('dictation.recording')}</span>
            </div>
          )}

          {/* Processing Status */}
          {isProcessing && (
            <div className="flex items-center gap-2 text-primary-600">
              <Loader2 className="w-5 h-5 animate-spin" />
              <span className="font-semibold">{t('dictation.processing')}</span>
            </div>
          )}
        </div>
      </div>

      {/* Transcribed Text */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
            {t('dictation.result')}
          </h3>
          {transcribedText && (
            <div className="flex gap-2">
              <button
                onClick={copyToClipboard}
                className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors font-medium flex items-center gap-2"
                aria-label={t('dictation.copyToClipboard')}
              >
                <Copy className="w-4 h-4" />
                {copied ? t('dictation.copied') : t('dictation.copyToClipboard')}
              </button>
              <button
                onClick={clearTranscript}
                className="px-4 py-2 bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-300 dark:hover:bg-gray-600 transition-colors font-medium"
              >
                {t('dictation.clear')}
              </button>
            </div>
          )}
        </div>

        {transcribedText ? (
          <div className="p-4 bg-gray-50 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded-lg min-h-[200px]">
            <p className="text-gray-800 dark:text-gray-200 whitespace-pre-wrap leading-relaxed">
              {transcribedText}
            </p>
          </div>
        ) : (
          <div className="p-4 bg-gray-50 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded-lg min-h-[200px] flex items-center justify-center">
            <p className="text-gray-500 dark:text-gray-400 text-center italic">
              {t('dictation.emptyResult')}
            </p>
          </div>
        )}

        {/* Paste to Active Window (Coming Soon) */}
        <div className="mt-4">
          <button
            disabled
            className="w-full px-4 py-2 bg-gray-100 dark:bg-gray-800 text-gray-400 dark:text-gray-500 rounded-lg cursor-not-allowed flex items-center justify-center gap-2"
            aria-label={t('dictation.pasteToWindow')}
          >
            <Send className="w-4 h-4" />
            {t('dictation.pasteToWindow')} ({t('dictation.comingSoon')})
          </button>
        </div>
      </div>

      {/* Instructions */}
      <div className="mt-8 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-blue-900 dark:text-blue-200 mb-3">
          {t('dictation.instructions.title')}
        </h3>
        <ol className="space-y-2 text-blue-800 dark:text-blue-300">
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold">
              1
            </span>
            <span>{t('dictation.instructions.step1')}</span>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold">
              2
            </span>
            <span>{t('dictation.instructions.step2')}</span>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold">
              3
            </span>
            <span>{t('dictation.instructions.step3')}</span>
          </li>
        </ol>
      </div>
    </div>
  )
}

export default DictationRecorder
