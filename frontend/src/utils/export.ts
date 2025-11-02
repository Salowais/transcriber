/**
 * Export utilities for meeting transcripts
 */

interface MeetingSegment {
  speaker_label: string
  text: string
  start_time: number
  end_time: number
  confidence: number
}

interface MeetingData {
  title: string
  created_at: string
  duration_seconds: number
  language: string
  segments: MeetingSegment[]
}

/**
 * Format seconds to HH:MM:SS
 */
function formatTime(seconds: number): string {
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const secs = Math.floor(seconds % 60)

  return [hours, minutes, secs]
    .map(v => v.toString().padStart(2, '0'))
    .join(':')
}

/**
 * Format date and time
 */
function formatDateTime(dateString: string): string {
  const date = new Date(dateString)
  return date.toLocaleString('en-US', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

/**
 * Export meeting transcript to Markdown format
 */
export function exportToMarkdown(meeting: MeetingData): void {
  let markdown = `# ${meeting.title}\n\n`
  markdown += `**Date:** ${formatDateTime(meeting.created_at)}\n`
  markdown += `**Duration:** ${formatTime(meeting.duration_seconds)}\n`
  markdown += `**Language:** ${meeting.language}\n\n`
  markdown += `## Transcript\n\n`

  for (const segment of meeting.segments) {
    const timestamp = formatTime(segment.start_time)
    markdown += `**${segment.speaker_label}** [${timestamp}]\n`
    markdown += `${segment.text}\n\n`
  }

  downloadFile(
    markdown,
    `${meeting.title.replace(/[^a-z0-9]/gi, '_')}_transcript.md`,
    'text/markdown'
  )
}

/**
 * Export meeting transcript to plain text format
 */
export function exportToText(meeting: MeetingData): void {
  let text = `${meeting.title}\n`
  text += `${'='.repeat(meeting.title.length)}\n\n`
  text += `Date: ${formatDateTime(meeting.created_at)}\n`
  text += `Duration: ${formatTime(meeting.duration_seconds)}\n`
  text += `Language: ${meeting.language}\n\n`
  text += `TRANSCRIPT\n`
  text += `${'='.repeat(50)}\n\n`

  for (const segment of meeting.segments) {
    const timestamp = formatTime(segment.start_time)
    text += `[${timestamp}] ${segment.speaker_label}:\n`
    text += `${segment.text}\n\n`
  }

  downloadFile(
    text,
    `${meeting.title.replace(/[^a-z0-9]/gi, '_')}_transcript.txt`,
    'text/plain'
  )
}

/**
 * Trigger browser download of file
 */
function downloadFile(content: string, filename: string, mimeType: string): void {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()

  // Cleanup
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}
