import { useState, useEffect, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import {
  X,
  Play,
  Pause,
  Volume2,
  Search,
  Download,
  Edit2,
  Check,
  FileText,
  FileCode
} from 'lucide-react'
import { exportToMarkdown, exportToText } from '../utils/export'

interface MeetingSegment {
  speaker_label: string
  text: string
  start_time: number
  end_time: number
  confidence: number
}

interface MeetingData {
  meeting_id: number
  title: string
  duration_seconds: number
  language: string
  created_at: string
  segments: MeetingSegment[]
}

interface MeetingViewerProps {
  meetingId: number
  onClose: () => void
}

export default function MeetingViewer({ meetingId, onClose }: MeetingViewerProps) {
  const { t } = useTranslation()
  const audioRef = useRef<HTMLAudioElement>(null)
  const transcriptRef = useRef<HTMLDivElement>(null)

  const [meeting, setMeeting] = useState<MeetingData | null>(null)
  const [loading, setLoading] = useState(true)
  const [isPlaying, setIsPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [volume, setVolume] = useState(1)
  const [playbackRate, setPlaybackRate] = useState(1)
  const [searchQuery, setSearchQuery] = useState('')
  const [editingSpeaker, setEditingSpeaker] = useState<number | null>(null)
  const [editedSpeakerLabels, setEditedSpeakerLabels] = useState<Record<number, string>>(
    {}
  )
  const [audioUrl, setAudioUrl] = useState<string>('')

  useEffect(() => {
    fetchMeetingData()
  }, [meetingId])

  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.volume = volume
    }
  }, [volume])

  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.playbackRate = playbackRate
    }
  }, [playbackRate])

  const fetchMeetingData = async () => {
    try {
      setLoading(true)

      // Fetch meeting metadata
      const metaResponse = await fetch('http://127.0.0.1:8000/meetings')
      const metaData = await metaResponse.json()
      const meetingMeta = metaData.meetings.find((m: any) => m.id === meetingId)

      // Fetch transcript
      const transcriptResponse = await fetch(
        `http://127.0.0.1:8000/meeting/${meetingId}/transcript`
      )
      const transcriptData = await transcriptResponse.json()

      setMeeting({
        ...transcriptData,
        created_at: meetingMeta?.created_at || new Date().toISOString()
      })

      // Set audio URL if available
      if (meetingMeta?.audio_path) {
        // Convert Windows path to file:// URL
        const audioPath = meetingMeta.audio_path.replace(/\\/g, '/')
        setAudioUrl(`file:///${audioPath}`)
      }
    } catch (error) {
      console.error('Failed to fetch meeting:', error)
    } finally {
      setLoading(false)
    }
  }

  const togglePlayPause = () => {
    if (audioRef.current) {
      if (isPlaying) {
        audioRef.current.pause()
      } else {
        audioRef.current.play()
      }
      setIsPlaying(!isPlaying)
    }
  }

  const handleTimeUpdate = () => {
    if (audioRef.current) {
      setCurrentTime(audioRef.current.currentTime)
    }
  }

  const handleLoadedMetadata = () => {
    if (audioRef.current) {
      setDuration(audioRef.current.duration)
    }
  }

  const handleSeek = (time: number) => {
    if (audioRef.current) {
      audioRef.current.currentTime = time
      setCurrentTime(time)
    }
  }

  const handleSegmentClick = (startTime: number) => {
    handleSeek(startTime)
    if (!isPlaying && audioRef.current) {
      audioRef.current.play()
      setIsPlaying(true)
    }

    // Scroll to segment
    const segmentElement = document.getElementById(`segment-${startTime}`)
    if (segmentElement) {
      segmentElement.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }

  const handleSpeakerEdit = (index: number, newLabel: string) => {
    setEditedSpeakerLabels({
      ...editedSpeakerLabels,
      [index]: newLabel
    })
    setEditingSpeaker(null)
  }

  const formatTime = (seconds: number): string => {
    if (isNaN(seconds)) return '00:00:00'

    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    const secs = Math.floor(seconds % 60)

    return [hours, minutes, secs]
      .map((v) => v.toString().padStart(2, '0'))
      .join(':')
  }

  const formatDate = (dateString: string): string => {
    const date = new Date(dateString)
    return date.toLocaleDateString(undefined, {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const getCurrentSegment = (): number => {
    if (!meeting) return -1

    for (let i = 0; i < meeting.segments.length; i++) {
      const seg = meeting.segments[i]
      if (currentTime >= seg.start_time && currentTime <= seg.end_time) {
        return i
      }
    }
    return -1
  }

  const getFilteredSegments = () => {
    if (!meeting) return []

    if (!searchQuery) return meeting.segments

    const query = searchQuery.toLowerCase()
    return meeting.segments.filter(
      (seg) =>
        seg.text.toLowerCase().includes(query) ||
        seg.speaker_label.toLowerCase().includes(query)
    )
  }

  const handleExport = (format: 'markdown' | 'txt' | 'pdf') => {
    if (!meeting) return

    const exportData = {
      ...meeting,
      segments: meeting.segments.map((seg, idx) => ({
        ...seg,
        speaker_label: editedSpeakerLabels[idx] || seg.speaker_label
      }))
    }

    switch (format) {
      case 'markdown':
        exportToMarkdown(exportData)
        break
      case 'txt':
        exportToText(exportData)
        break
      case 'pdf':
        alert(t('meetingViewer.exportPdfComingSoon'))
        break
    }
  }

  if (loading) {
    return (
      <div className="h-full flex items-center justify-center bg-gray-50 dark:bg-gray-900">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">
            {t('meetingViewer.loading')}
          </p>
        </div>
      </div>
    )
  }

  if (!meeting) {
    return (
      <div className="h-full flex items-center justify-center bg-gray-50 dark:bg-gray-900">
        <div className="text-center">
          <p className="text-gray-600 dark:text-gray-400">
            {t('meetingViewer.notFound')}
          </p>
          <button
            onClick={onClose}
            className="mt-4 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700"
          >
            {t('meetingViewer.back')}
          </button>
        </div>
      </div>
    )
  }

  const currentSegmentIndex = getCurrentSegment()
  const filteredSegments = getFilteredSegments()

  return (
    <div className="h-full flex flex-col bg-gray-50 dark:bg-gray-900">
      {/* Header */}
      <div className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex-1">
            <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
              {meeting.title}
            </h2>
            <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
              {formatDate(meeting.created_at)} • {formatTime(meeting.duration_seconds)} •{' '}
              {meeting.language.toUpperCase()}
            </p>
          </div>

          <div className="flex items-center gap-2">
            {/* Export Dropdown */}
            <div className="relative group">
              <button className="px-4 py-2 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 font-medium flex items-center gap-2">
                <Download className="w-4 h-4" />
                {t('meetingViewer.export')}
              </button>

              <div className="absolute right-0 mt-2 w-48 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-10">
                <button
                  onClick={() => handleExport('markdown')}
                  className="w-full px-4 py-2 text-left text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 flex items-center gap-2 rounded-t-lg"
                >
                  <FileCode className="w-4 h-4" />
                  Markdown
                </button>
                <button
                  onClick={() => handleExport('txt')}
                  className="w-full px-4 py-2 text-left text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 flex items-center gap-2"
                >
                  <FileText className="w-4 h-4" />
                  Plain Text
                </button>
                <button
                  onClick={() => handleExport('pdf')}
                  className="w-full px-4 py-2 text-left text-gray-400 dark:text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-700 flex items-center gap-2 rounded-b-lg cursor-not-allowed"
                >
                  <FileText className="w-4 h-4" />
                  PDF (Coming Soon)
                </button>
              </div>
            </div>

            <button
              onClick={onClose}
              className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg"
            >
              <X className="w-5 h-5 text-gray-600 dark:text-gray-400" />
            </button>
          </div>
        </div>
      </div>

      <div className="flex-1 flex overflow-hidden">
        {/* Audio Player Panel */}
        <div className="w-80 bg-white dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700 flex flex-col">
          <div className="p-6 flex-1 flex flex-col">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              {t('meetingViewer.audioPlayer')}
            </h3>

            {/* Audio Element */}
            {audioUrl && (
              <audio
                ref={audioRef}
                src={audioUrl}
                onTimeUpdate={handleTimeUpdate}
                onLoadedMetadata={handleLoadedMetadata}
                onEnded={() => setIsPlaying(false)}
              />
            )}

            {/* Waveform Placeholder */}
            <div className="h-24 bg-gray-100 dark:bg-gray-700 rounded-lg mb-4 flex items-center justify-center">
              <div className="text-gray-400 text-sm">
                {audioUrl ? t('meetingViewer.audioLoaded') : t('meetingViewer.noAudio')}
              </div>
            </div>

            {/* Seek Bar */}
            <div className="mb-4">
              <input
                type="range"
                min={0}
                max={duration || 0}
                value={currentTime}
                onChange={(e) => handleSeek(parseFloat(e.target.value))}
                className="w-full"
                disabled={!audioUrl}
              />
              <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400 mt-1">
                <span>{formatTime(currentTime)}</span>
                <span>{formatTime(duration)}</span>
              </div>
            </div>

            {/* Controls */}
            <div className="space-y-4">
              {/* Play/Pause */}
              <button
                onClick={togglePlayPause}
                disabled={!audioUrl}
                className="w-full py-3 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
              >
                {isPlaying ? (
                  <>
                    <Pause className="w-5 h-5" />
                    {t('meetingViewer.pause')}
                  </>
                ) : (
                  <>
                    <Play className="w-5 h-5" />
                    {t('meetingViewer.play')}
                  </>
                )}
              </button>

              {/* Volume */}
              <div>
                <label className="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300 mb-2">
                  <Volume2 className="w-4 h-4" />
                  {t('meetingViewer.volume')}
                </label>
                <input
                  type="range"
                  min={0}
                  max={1}
                  step={0.1}
                  value={volume}
                  onChange={(e) => setVolume(parseFloat(e.target.value))}
                  className="w-full"
                />
              </div>

              {/* Playback Speed */}
              <div>
                <label className="text-sm text-gray-700 dark:text-gray-300 mb-2 block">
                  {t('meetingViewer.playbackSpeed')}
                </label>
                <div className="grid grid-cols-4 gap-2">
                  {[0.5, 1, 1.5, 2].map((speed) => (
                    <button
                      key={speed}
                      onClick={() => setPlaybackRate(speed)}
                      className={`py-2 rounded-lg text-sm font-medium ${
                        playbackRate === speed
                          ? 'bg-primary-600 text-white'
                          : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                      }`}
                    >
                      {speed}x
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Transcript Panel */}
        <div className="flex-1 flex flex-col">
          {/* Search Bar */}
          <div className="p-4 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input
                type="text"
                placeholder={t('meetingViewer.searchTranscript')}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-10 pr-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              />
            </div>
          </div>

          {/* Transcript Segments */}
          <div
            ref={transcriptRef}
            className="flex-1 overflow-y-auto p-6 space-y-4"
          >
            {filteredSegments.length === 0 ? (
              <div className="text-center text-gray-500 dark:text-gray-400 py-12">
                {t('meetingViewer.noSegments')}
              </div>
            ) : (
              filteredSegments.map((segment, index) => {
                const originalIndex = meeting.segments.indexOf(segment)
                const isActive = currentSegmentIndex === originalIndex
                const displayLabel =
                  editedSpeakerLabels[originalIndex] || segment.speaker_label

                return (
                  <div
                    key={originalIndex}
                    id={`segment-${segment.start_time}`}
                    className={`p-4 rounded-lg cursor-pointer transition-colors ${
                      isActive
                        ? 'bg-primary-100 dark:bg-primary-900/30 border-l-4 border-primary-600'
                        : 'bg-white dark:bg-gray-800 hover:bg-gray-50 dark:hover:bg-gray-700'
                    }`}
                    onClick={() => handleSegmentClick(segment.start_time)}
                  >
                    <div className="flex items-start justify-between mb-2">
                      <div className="flex items-center gap-2">
                        {editingSpeaker === originalIndex ? (
                          <input
                            type="text"
                            value={displayLabel}
                            onChange={(e) =>
                              handleSpeakerEdit(originalIndex, e.target.value)
                            }
                            onBlur={() => setEditingSpeaker(null)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') {
                                setEditingSpeaker(null)
                              }
                            }}
                            autoFocus
                            className="px-2 py-1 text-sm font-semibold bg-white dark:bg-gray-700 border border-primary-600 rounded"
                            onClick={(e) => e.stopPropagation()}
                          />
                        ) : (
                          <>
                            <span className="text-sm font-semibold text-gray-900 dark:text-white">
                              {displayLabel}
                            </span>
                            <button
                              onClick={(e) => {
                                e.stopPropagation()
                                setEditingSpeaker(originalIndex)
                              }}
                              className="p-1 hover:bg-gray-200 dark:hover:bg-gray-600 rounded"
                            >
                              <Edit2 className="w-3 h-3 text-gray-500" />
                            </button>
                          </>
                        )}
                      </div>
                      <span className="text-xs text-gray-500 dark:text-gray-400">
                        {formatTime(segment.start_time)}
                      </span>
                    </div>
                    <p className="text-gray-700 dark:text-gray-300 leading-relaxed">
                      {segment.text}
                    </p>
                  </div>
                )
              })
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
