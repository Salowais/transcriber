import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import {
  X,
  Save,
  TestTube,
  Loader2,
  Check,
  AlertCircle,
  Folder,
  Trash2,
  Mic,
  Radio,
  Brain,
  Globe,
  HardDrive,
  Keyboard
} from 'lucide-react'

interface SettingsProps {
  isOpen: boolean
  onClose: () => void
}

interface Settings {
  // LLM Configuration
  llm_provider: string
  llm_api_key: string
  llm_base_url: string
  llm_model_name: string

  // Audio Settings
  default_microphone_device: string | null
  default_loopback_device: string | null
  sample_rate: string
  audio_quality: string

  // Auto-Detection Settings
  auto_detection_enabled: boolean
  detection_threshold_db: string
  silence_timeout_minutes: string
  minimum_duration_seconds: string

  // Language Settings
  default_language: string
  ui_language: string
  enable_code_switching: boolean

  // Storage Settings
  audio_file_location: string
  database_location: string

  // Hotkey Settings
  hotkey: string
}

const Settings = ({ isOpen, onClose }: SettingsProps) => {
  const { t, i18n } = useTranslation()

  const [settings, setSettings] = useState<Settings | null>(null)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState<{ status: string; message: string } | null>(null)
  const [storageUsage, setStorageUsage] = useState<{ total_size: string; audio_files: number } | null>(null)
  const [activeTab, setActiveTab] = useState<string>('llm')

  useEffect(() => {
    if (isOpen) {
      loadSettings()
      loadStorageUsage()
    }
  }, [isOpen])

  const loadSettings = async () => {
    try {
      setLoading(true)
      const response = await fetch('http://localhost:8000/settings')
      const data = await response.json()
      setSettings(data)
    } catch (error) {
      console.error('Failed to load settings:', error)
    } finally {
      setLoading(false)
    }
  }

  const loadStorageUsage = async () => {
    try {
      const response = await fetch('http://localhost:8000/settings/storage/usage')
      const data = await response.json()
      setStorageUsage(data)
    } catch (error) {
      console.error('Failed to load storage usage:', error)
    }
  }

  const saveSettings = async () => {
    if (!settings) return

    try {
      setSaving(true)
      const response = await fetch('http://localhost:8000/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings)
      })

      if (response.ok) {
        const updated = await response.json()
        setSettings(updated)

        // Update UI language if changed
        if (updated.ui_language !== i18n.language) {
          i18n.changeLanguage(updated.ui_language)
          document.documentElement.dir = updated.ui_language === 'ar' ? 'rtl' : 'ltr'
        }

        // Show success message
        setTestResult({ status: 'success', message: t('settings.saveSuccess') })
        setTimeout(() => setTestResult(null), 3000)
      }
    } catch (error) {
      console.error('Failed to save settings:', error)
      setTestResult({ status: 'error', message: t('settings.saveError') })
    } finally {
      setSaving(false)
    }
  }

  const testLLMConnection = async () => {
    try {
      setTesting(true)
      setTestResult(null)

      const response = await fetch('http://localhost:8000/settings/test-llm', {
        method: 'POST'
      })

      const result = await response.json()
      setTestResult(result)
    } catch (error) {
      setTestResult({ status: 'error', message: t('settings.testError') })
    } finally {
      setTesting(false)
    }
  }

  const clearOldRecordings = async (days: number) => {
    if (!confirm(t('settings.confirmClear', { days }))) return

    try {
      const response = await fetch(`http://localhost:8000/settings/storage/clear?days_old=${days}`, {
        method: 'POST'
      })

      if (response.ok) {
        const result = await response.json()
        alert(t('settings.clearSuccess', { count: result.deleted_count, space: result.freed_space }))
        loadStorageUsage()
      }
    } catch (error) {
      console.error('Failed to clear recordings:', error)
    }
  }

  const updateSetting = (key: keyof Settings, value: any) => {
    if (!settings) return
    setSettings({ ...settings, [key]: value })
  }

  if (!isOpen) return null
  if (loading || !settings) {
    return (
      <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
        <div className="bg-white dark:bg-gray-800 rounded-lg p-8">
          <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
        </div>
      </div>
    )
  }

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-xl w-full max-w-4xl max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700">
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
            {t('settings.title')}
          </h2>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <X className="w-5 h-5 text-gray-500 dark:text-gray-400" />
          </button>
        </div>

        {/* Tab Navigation */}
        <div className="border-b border-gray-200 dark:border-gray-700 px-6">
          <nav className="flex gap-4 -mb-px overflow-x-auto">
            {[
              { id: 'llm', icon: Brain, label: t('settings.tabs.llm') },
              { id: 'audio', icon: Mic, label: t('settings.tabs.audio') },
              { id: 'detection', icon: Radio, label: t('settings.tabs.detection') },
              { id: 'language', icon: Globe, label: t('settings.tabs.language') },
              { id: 'storage', icon: HardDrive, label: t('settings.tabs.storage') },
              { id: 'hotkey', icon: Keyboard, label: t('settings.tabs.hotkey') }
            ].map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`py-3 px-4 border-b-2 font-medium text-sm transition-colors flex items-center gap-2 whitespace-nowrap ${
                  activeTab === tab.id
                    ? 'border-primary-600 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300 dark:text-gray-400 dark:hover:text-gray-300'
                }`}
              >
                <tab.icon className="w-4 h-4" />
                {tab.label}
              </button>
            ))}
          </nav>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6">
          {/* LLM Configuration */}
          {activeTab === 'llm' && (
            <div className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.llm.provider')}
                </label>
                <select
                  value={settings.llm_provider}
                  onChange={e => updateSetting('llm_provider', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                >
                  <option value="lm_studio">LM Studio</option>
                  <option value="openai">OpenAI</option>
                  <option value="anthropic">Anthropic</option>
                  <option value="custom">Custom</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.llm.apiKey')}
                </label>
                <input
                  type="password"
                  value={settings.llm_api_key}
                  onChange={e => updateSetting('llm_api_key', e.target.value)}
                  placeholder={t('settings.llm.apiKeyPlaceholder')}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.llm.baseUrl')}
                </label>
                <input
                  type="text"
                  value={settings.llm_base_url}
                  onChange={e => updateSetting('llm_base_url', e.target.value)}
                  placeholder="http://localhost:1234/v1"
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.llm.modelName')}
                </label>
                <input
                  type="text"
                  value={settings.llm_model_name}
                  onChange={e => updateSetting('llm_model_name', e.target.value)}
                  placeholder="llama-3.2-3b-instruct"
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
              </div>

              <button
                onClick={testLLMConnection}
                disabled={testing}
                className="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg font-medium transition-colors flex items-center gap-2"
              >
                {testing ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <TestTube className="w-4 h-4" />
                )}
                {t('settings.llm.testConnection')}
              </button>

              {testResult && (
                <div
                  className={`p-4 rounded-lg flex items-center gap-2 ${
                    testResult.status === 'success'
                      ? 'bg-green-50 dark:bg-green-900/20 text-green-800 dark:text-green-200'
                      : 'bg-red-50 dark:bg-red-900/20 text-red-800 dark:text-red-200'
                  }`}
                >
                  {testResult.status === 'success' ? (
                    <Check className="w-5 h-5" />
                  ) : (
                    <AlertCircle className="w-5 h-5" />
                  )}
                  <span>{testResult.message}</span>
                </div>
              )}
            </div>
          )}

          {/* Audio Settings */}
          {activeTab === 'audio' && (
            <div className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.audio.sampleRate')}
                </label>
                <select
                  value={settings.sample_rate}
                  onChange={e => updateSetting('sample_rate', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                >
                  <option value="16000">16 kHz (Recommended)</option>
                  <option value="48000">48 kHz (High Quality)</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.audio.quality')}: {settings.audio_quality}%
                </label>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={settings.audio_quality}
                  onChange={e => updateSetting('audio_quality', e.target.value)}
                  className="w-full"
                />
              </div>

              <div className="text-sm text-gray-600 dark:text-gray-400">
                {t('settings.audio.deviceNote')}
              </div>
            </div>
          )}

          {/* Auto-Detection Settings */}
          {activeTab === 'detection' && (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                  {t('settings.detection.enabled')}
                </label>
                <button
                  onClick={() => updateSetting('auto_detection_enabled', !settings.auto_detection_enabled)}
                  className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                    settings.auto_detection_enabled ? 'bg-primary-600' : 'bg-gray-300 dark:bg-gray-600'
                  }`}
                >
                  <span
                    className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                      settings.auto_detection_enabled ? 'translate-x-6' : 'translate-x-1'
                    }`}
                  />
                </button>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.detection.threshold')}: {settings.detection_threshold_db} dB
                </label>
                <input
                  type="range"
                  min="-60"
                  max="-20"
                  value={settings.detection_threshold_db}
                  onChange={e => updateSetting('detection_threshold_db', e.target.value)}
                  className="w-full"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.detection.silenceTimeout')}: {settings.silence_timeout_minutes} {t('settings.detection.minutes')}
                </label>
                <input
                  type="range"
                  min="1"
                  max="30"
                  value={settings.silence_timeout_minutes}
                  onChange={e => updateSetting('silence_timeout_minutes', e.target.value)}
                  className="w-full"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.detection.minimumDuration')}: {settings.minimum_duration_seconds} {t('settings.detection.seconds')}
                </label>
                <input
                  type="range"
                  min="1"
                  max="10"
                  value={settings.minimum_duration_seconds}
                  onChange={e => updateSetting('minimum_duration_seconds', e.target.value)}
                  className="w-full"
                />
              </div>
            </div>
          )}

          {/* Language Settings */}
          {activeTab === 'language' && (
            <div className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.language.defaultLanguage')}
                </label>
                <select
                  value={settings.default_language}
                  onChange={e => updateSetting('default_language', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                >
                  <option value="auto">{t('settings.language.autoDetect')}</option>
                  <option value="en">{t('settings.language.english')}</option>
                  <option value="ar">{t('settings.language.arabic')}</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.language.uiLanguage')}
                </label>
                <select
                  value={settings.ui_language}
                  onChange={e => updateSetting('ui_language', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                >
                  <option value="en">English</option>
                  <option value="ar">العربية</option>
                </select>
              </div>

              <div className="flex items-center justify-between">
                <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                  {t('settings.language.codeSwitching')}
                </label>
                <button
                  onClick={() => updateSetting('enable_code_switching', !settings.enable_code_switching)}
                  className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                    settings.enable_code_switching ? 'bg-primary-600' : 'bg-gray-300 dark:bg-gray-600'
                  }`}
                >
                  <span
                    className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                      settings.enable_code_switching ? 'translate-x-6' : 'translate-x-1'
                    }`}
                  />
                </button>
              </div>
            </div>
          )}

          {/* Storage Settings */}
          {activeTab === 'storage' && (
            <div className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.storage.audioLocation')}
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={settings.audio_file_location}
                    onChange={e => updateSetting('audio_file_location', e.target.value)}
                    placeholder={t('settings.storage.defaultLocation')}
                    className="flex-1 px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  />
                  <button className="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg font-medium transition-colors flex items-center gap-2">
                    <Folder className="w-4 h-4" />
                    {t('settings.storage.browse')}
                  </button>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.storage.databaseLocation')}
                </label>
                <input
                  type="text"
                  value={settings.database_location}
                  readOnly
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-gray-100 dark:bg-gray-600 text-gray-700 dark:text-gray-300"
                />
              </div>

              {storageUsage && (
                <div className="bg-gray-50 dark:bg-gray-700 p-4 rounded-lg">
                  <h4 className="font-medium text-gray-900 dark:text-white mb-2">
                    {t('settings.storage.usage')}
                  </h4>
                  <div className="space-y-1 text-sm text-gray-600 dark:text-gray-400">
                    <div>{t('settings.storage.totalSize')}: {storageUsage.total_size}</div>
                    <div>{t('settings.storage.audioFiles')}: {storageUsage.audio_files}</div>
                  </div>
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.storage.clearOld')}
                </label>
                <div className="flex gap-2">
                  <button
                    onClick={() => clearOldRecordings(30)}
                    className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg font-medium transition-colors flex items-center gap-2"
                  >
                    <Trash2 className="w-4 h-4" />
                    {t('settings.storage.clear30Days')}
                  </button>
                  <button
                    onClick={() => clearOldRecordings(90)}
                    className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg font-medium transition-colors flex items-center gap-2"
                  >
                    <Trash2 className="w-4 h-4" />
                    {t('settings.storage.clear90Days')}
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Hotkey Settings */}
          {activeTab === 'hotkey' && (
            <div className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('settings.hotkey.current')}
                </label>
                <input
                  type="text"
                  value={settings.hotkey}
                  readOnly
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-gray-100 dark:bg-gray-600 text-gray-700 dark:text-gray-300"
                />
              </div>

              <div className="bg-blue-50 dark:bg-blue-900/20 p-4 rounded-lg">
                <p className="text-sm text-blue-800 dark:text-blue-200">
                  {t('settings.hotkey.comingSoon')}
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 p-6 border-t border-gray-200 dark:border-gray-700">
          <button
            onClick={onClose}
            className="px-4 py-2 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg font-medium transition-colors"
          >
            {t('settings.cancel')}
          </button>
          <button
            onClick={saveSettings}
            disabled={saving}
            className="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg font-medium transition-colors flex items-center gap-2"
          >
            {saving ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Save className="w-4 h-4" />
            )}
            {t('settings.save')}
          </button>
        </div>
      </div>
    </div>
  )
}

export default Settings
