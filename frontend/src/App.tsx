import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Mic, FileText, Settings, Languages } from 'lucide-react'

function App() {
  const { t, i18n } = useTranslation()
  const [activeTab, setActiveTab] = useState<'dictation' | 'meetings'>('dictation')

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
              className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
              aria-label="Settings"
            >
              <Settings className="w-5 h-5 text-gray-600 dark:text-gray-300" />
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
          </nav>
        </div>
      </div>

      {/* Main Content */}
      <main className="flex-1 overflow-auto">
        {activeTab === 'dictation' ? (
          <DictationView />
        ) : (
          <MeetingsView />
        )}
      </main>

      {/* Status Bar */}
      <footer className="bg-white dark:bg-gray-800 border-t border-gray-200 dark:border-gray-700 px-6 py-2">
        <div className="flex items-center justify-between text-sm text-gray-600 dark:text-gray-400">
          <span>{t('status.ready')}</span>
          <span>{t('hotkey.label')}: Ctrl+Shift+Space</span>
        </div>
      </footer>
    </div>
  )
}

// Dictation View Component
function DictationView() {
  const { t } = useTranslation()

  return (
    <div className="max-w-4xl mx-auto py-12 px-6">
      <div className="text-center">
        <div className="inline-flex items-center justify-center w-24 h-24 bg-primary-100 dark:bg-primary-900/20 rounded-full mb-6">
          <Mic className="w-12 h-12 text-primary-600" />
        </div>

        <h2 className="text-3xl font-bold text-gray-900 dark:text-white mb-4">
          {t('dictation.title')}
        </h2>

        <p className="text-lg text-gray-600 dark:text-gray-400 mb-8">
          {t('dictation.description')}
        </p>

        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-8 mb-8">
          <h3 className="text-xl font-semibold mb-4 text-gray-900 dark:text-white">
            {t('dictation.instructions.title')}
          </h3>

          <ol className="text-left space-y-3 text-gray-700 dark:text-gray-300">
            <li className="flex items-start gap-3">
              <span className="flex-shrink-0 w-6 h-6 bg-primary-600 text-white rounded-full flex items-center justify-center text-sm font-bold">
                1
              </span>
              <span>{t('dictation.instructions.step1')}</span>
            </li>
            <li className="flex items-start gap-3">
              <span className="flex-shrink-0 w-6 h-6 bg-primary-600 text-white rounded-full flex items-center justify-center text-sm font-bold">
                2
              </span>
              <span>{t('dictation.instructions.step2')}</span>
            </li>
            <li className="flex items-start gap-3">
              <span className="flex-shrink-0 w-6 h-6 bg-primary-600 text-white rounded-full flex items-center justify-center text-sm font-bold">
                3
              </span>
              <span>{t('dictation.instructions.step3')}</span>
            </li>
          </ol>
        </div>

        <div className="text-sm text-gray-500 dark:text-gray-400">
          {t('dictation.features')}
        </div>
      </div>
    </div>
  )
}

// Meetings View Component
function MeetingsView() {
  const { t } = useTranslation()

  return (
    <div className="max-w-6xl mx-auto py-8 px-6">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
          {t('meetings.title')}
        </h2>

        <button className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors font-medium">
          {t('meetings.newMeeting')}
        </button>
      </div>

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow">
        <div className="p-12 text-center text-gray-500 dark:text-gray-400">
          <FileText className="w-16 h-16 mx-auto mb-4 opacity-50" />
          <p>{t('meetings.empty')}</p>
        </div>
      </div>
    </div>
  )
}

export default App
