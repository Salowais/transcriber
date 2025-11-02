import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Mic, FileText, Settings as SettingsIcon, Languages, Radio } from 'lucide-react'
import OnlineMeetingRecorder from './components/OnlineMeetingRecorder'
import DictationRecorder from './components/DictationRecorder'
import MeetingList from './components/MeetingList'
import MeetingViewer from './components/MeetingViewer'
import Settings from './components/Settings'

function App() {
  const { t, i18n } = useTranslation()
  const [activeTab, setActiveTab] = useState<'dictation' | 'meetings' | 'onlineMeeting'>('dictation')
  const [selectedMeetingId, setSelectedMeetingId] = useState<number | null>(null)
  const [showSettings, setShowSettings] = useState(false)

  const toggleLanguage = () => {
    const newLang = i18n.language === 'en' ? 'ar' : 'en'
    i18n.changeLanguage(newLang)
    document.documentElement.dir = newLang === 'ar' ? 'rtl' : 'ltr'
  }

  return (
    <div className="h-screen flex flex-col bg-gray-50 dark:bg-gray-900">
      {/* Header */}
      <header className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Mic className="w-8 h-8 text-primary-600" />
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              {t('app.title')}
            </h1>
          </div>

          <div className="flex items-center gap-4">
            <button
              onClick={toggleLanguage}
              className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
              aria-label="Toggle language"
            >
              <Languages className="w-5 h-5 text-gray-600 dark:text-gray-300" />
            </button>

            <button
              onClick={() => setShowSettings(true)}
              className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
              aria-label="Settings"
            >
              <SettingsIcon className="w-5 h-5 text-gray-600 dark:text-gray-300" />
            </button>
          </div>
        </div>
      </header>

      {/* Tab Navigation */}
      <div className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
        <div className="px-6">
          <nav className="flex gap-8" aria-label="Tabs">
            <button
              onClick={() => setActiveTab('dictation')}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                activeTab === 'dictation'
                  ? 'border-primary-600 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <div className="flex items-center gap-2">
                <Mic className="w-4 h-4" />
                {t('tabs.dictation')}
              </div>
            </button>

            <button
              onClick={() => setActiveTab('meetings')}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                activeTab === 'meetings'
                  ? 'border-primary-600 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <div className="flex items-center gap-2">
                <FileText className="w-4 h-4" />
                {t('tabs.meetings')}
              </div>
            </button>

            <button
              onClick={() => setActiveTab('onlineMeeting')}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                activeTab === 'onlineMeeting'
                  ? 'border-primary-600 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <div className="flex items-center gap-2">
                <Radio className="w-4 h-4" />
                {t('tabs.onlineMeeting')}
              </div>
            </button>
          </nav>
        </div>
      </div>

      {/* Main Content */}
      <main className="flex-1 overflow-auto">
        {activeTab === 'dictation' ? (
          <DictationRecorder />
        ) : activeTab === 'meetings' ? (
          selectedMeetingId !== null ? (
            <MeetingViewer
              meetingId={selectedMeetingId}
              onClose={() => setSelectedMeetingId(null)}
            />
          ) : (
            <MeetingList onSelectMeeting={setSelectedMeetingId} />
          )
        ) : (
          <OnlineMeetingRecorder />
        )}
      </main>

      {/* Status Bar */}
      <footer className="bg-white dark:bg-gray-800 border-t border-gray-200 dark:border-gray-700 px-6 py-2">
        <div className="flex items-center justify-between text-sm text-gray-600 dark:text-gray-400">
          <span>{t('status.ready')}</span>
          <span>{t('hotkey.label')}: Ctrl+Shift+Space</span>
        </div>
      </footer>

      {/* Settings Modal */}
      <Settings isOpen={showSettings} onClose={() => setShowSettings(false)} />
    </div>
  )
}

export default App
