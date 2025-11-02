import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import {
  FileText,
  Search,
  Clock,
  Calendar,
  Mic,
  Radio,
  Users,
  FileType,
  Trash2,
  ChevronLeft,
  ChevronRight
} from 'lucide-react'

interface Meeting {
  id: number
  title: string
  duration_seconds: number
  language: string
  recording_type: string
  created_at: string
  audio_path?: string
  source_application?: string
  word_count?: number
  speaker_count?: number
}

interface MeetingListProps {
  onSelectMeeting: (meetingId: number) => void
}

export default function MeetingList({ onSelectMeeting }: MeetingListProps) {
  const { t } = useTranslation()
  const [meetings, setMeetings] = useState<Meeting[]>([])
  const [filteredMeetings, setFilteredMeetings] = useState<Meeting[]>([])
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')
  const [sortBy, setSortBy] = useState<'date' | 'duration' | 'title'>('date')
  const [currentPage, setCurrentPage] = useState(1)
  const [deleteConfirm, setDeleteConfirm] = useState<number | null>(null)
  const itemsPerPage = 20

  useEffect(() => {
    fetchMeetings()
  }, [])

  useEffect(() => {
    filterAndSortMeetings()
  }, [meetings, searchQuery, sortBy])

  const fetchMeetings = async () => {
    try {
      setLoading(true)
      const response = await fetch('http://127.0.0.1:8000/meetings')
      const data = await response.json()

      // Calculate word count and speaker count for each meeting
      const meetingsWithStats = await Promise.all(
        data.meetings.map(async (meeting: Meeting) => {
          try {
            const transcriptResponse = await fetch(
              `http://127.0.0.1:8000/meeting/${meeting.id}/transcript`
            )
            const transcript = await transcriptResponse.json()

            const wordCount = transcript.segments.reduce(
              (count: number, seg: any) => count + seg.text.split(/\s+/).length,
              0
            )

            const speakers = new Set(
              transcript.segments.map((seg: any) => seg.speaker_label)
            )

            return {
              ...meeting,
              word_count: wordCount,
              speaker_count: speakers.size
            }
          } catch {
            return {
              ...meeting,
              word_count: 0,
              speaker_count: 0
            }
          }
        })
      )

      setMeetings(meetingsWithStats)
    } catch (error) {
      console.error('Failed to fetch meetings:', error)
    } finally {
      setLoading(false)
    }
  }

  const filterAndSortMeetings = () => {
    let filtered = meetings

    // Apply search filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      filtered = meetings.filter(
        (meeting) =>
          meeting.title.toLowerCase().includes(query) ||
          meeting.created_at.toLowerCase().includes(query)
      )
    }

    // Apply sorting
    const sorted = [...filtered].sort((a, b) => {
      switch (sortBy) {
        case 'date':
          return new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
        case 'duration':
          return b.duration_seconds - a.duration_seconds
        case 'title':
          return a.title.localeCompare(b.title)
        default:
          return 0
      }
    })

    setFilteredMeetings(sorted)
    setCurrentPage(1)
  }

  const handleDelete = async (meetingId: number) => {
    if (deleteConfirm !== meetingId) {
      setDeleteConfirm(meetingId)
      setTimeout(() => setDeleteConfirm(null), 3000)
      return
    }

    try {
      await fetch(`http://127.0.0.1:8000/meeting/${meetingId}`, {
        method: 'DELETE'
      })
      setMeetings(meetings.filter((m) => m.id !== meetingId))
      setDeleteConfirm(null)
    } catch (error) {
      console.error('Failed to delete meeting:', error)
    }
  }

  const formatDuration = (seconds: number): string => {
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    const secs = seconds % 60

    return [hours, minutes, secs]
      .map((v) => v.toString().padStart(2, '0'))
      .join(':')
  }

  const formatDate = (dateString: string): string => {
    const date = new Date(dateString)
    return date.toLocaleDateString(undefined, {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  // Pagination
  const totalPages = Math.ceil(filteredMeetings.length / itemsPerPage)
  const startIndex = (currentPage - 1) * itemsPerPage
  const endIndex = startIndex + itemsPerPage
  const currentMeetings = filteredMeetings.slice(startIndex, endIndex)

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">
            {t('meetingList.loading')}
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto py-8 px-6">
      {/* Header */}
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-4">
          {t('meetingList.title')}
        </h2>

        {/* Search and Sort Bar */}
        <div className="flex flex-col sm:flex-row gap-4">
          {/* Search */}
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder={t('meetingList.searchPlaceholder')}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-10 pr-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
          </div>

          {/* Sort */}
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as 'date' | 'duration' | 'title')}
            className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          >
            <option value="date">{t('meetingList.sortByDate')}</option>
            <option value="duration">{t('meetingList.sortByDuration')}</option>
            <option value="title">{t('meetingList.sortByTitle')}</option>
          </select>
        </div>
      </div>

      {/* Meetings Grid */}
      {currentMeetings.length === 0 ? (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-12 text-center">
          <FileText className="w-16 h-16 mx-auto mb-4 text-gray-400 opacity-50" />
          <p className="text-gray-500 dark:text-gray-400">
            {searchQuery
              ? t('meetingList.noResults')
              : t('meetingList.empty')}
          </p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
            {currentMeetings.map((meeting) => (
              <div
                key={meeting.id}
                className="bg-white dark:bg-gray-800 rounded-lg shadow hover:shadow-lg transition-shadow cursor-pointer border border-gray-200 dark:border-gray-700"
              >
                <div
                  onClick={() => onSelectMeeting(meeting.id)}
                  className="p-6"
                >
                  {/* Title */}
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3 truncate">
                    {meeting.title}
                  </h3>

                  {/* Metadata */}
                  <div className="space-y-2 mb-4">
                    {/* Date */}
                    <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                      <Calendar className="w-4 h-4" />
                      <span>{formatDate(meeting.created_at)}</span>
                    </div>

                    {/* Duration */}
                    <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                      <Clock className="w-4 h-4" />
                      <span>{formatDuration(meeting.duration_seconds)}</span>
                    </div>

                    {/* Recording Type */}
                    <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                      {meeting.recording_type === 'system_audio' ? (
                        <>
                          <Radio className="w-4 h-4" />
                          <span>{t('meetingList.systemAudio')}</span>
                        </>
                      ) : (
                        <>
                          <Mic className="w-4 h-4" />
                          <span>{t('meetingList.microphone')}</span>
                        </>
                      )}
                    </div>

                    {/* Language */}
                    <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                      <FileType className="w-4 h-4" />
                      <span>{meeting.language?.toUpperCase() || 'AUTO'}</span>
                    </div>
                  </div>

                  {/* Stats */}
                  <div className="flex items-center gap-4 pt-3 border-t border-gray-200 dark:border-gray-700">
                    {meeting.speaker_count !== undefined && (
                      <div className="flex items-center gap-1 text-sm text-gray-600 dark:text-gray-400">
                        <Users className="w-4 h-4" />
                        <span>{meeting.speaker_count}</span>
                      </div>
                    )}
                    {meeting.word_count !== undefined && (
                      <div className="text-sm text-gray-600 dark:text-gray-400">
                        {meeting.word_count.toLocaleString()} {t('meetingList.words')}
                      </div>
                    )}
                  </div>
                </div>

                {/* Delete Button */}
                <div className="px-6 pb-4">
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      handleDelete(meeting.id)
                    }}
                    className={`w-full px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                      deleteConfirm === meeting.id
                        ? 'bg-red-600 text-white hover:bg-red-700'
                        : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                    }`}
                  >
                    <div className="flex items-center justify-center gap-2">
                      <Trash2 className="w-4 h-4" />
                      <span>
                        {deleteConfirm === meeting.id
                          ? t('meetingList.confirmDelete')
                          : t('meetingList.delete')}
                      </span>
                    </div>
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-2">
              <button
                onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                disabled={currentPage === 1}
                className="p-2 rounded-lg border border-gray-300 dark:border-gray-600 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-100 dark:hover:bg-gray-700"
              >
                <ChevronLeft className="w-5 h-5" />
              </button>

              <span className="text-sm text-gray-600 dark:text-gray-400">
                {t('meetingList.pageInfo', {
                  current: currentPage,
                  total: totalPages
                })}
              </span>

              <button
                onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                disabled={currentPage === totalPages}
                className="p-2 rounded-lg border border-gray-300 dark:border-gray-600 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-100 dark:hover:bg-gray-700"
              >
                <ChevronRight className="w-5 h-5" />
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
