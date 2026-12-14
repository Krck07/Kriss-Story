import { useState, useEffect } from 'react'
import { ChevronLeft, Save, CheckCircle, AlertCircle, Loader2, TestTube } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Input } from '../components/ui/Input'
import { Badge } from '../components/ui/Badge'
import { clsx } from 'clsx'

interface BackendConfig {
  name: string
  baseUrl: string
  apiKey: string
  defaultModel: string
  timeout: number
  configured: boolean
  models: string[]
}

interface ProviderConfig {
  name: string
  baseUrl: string
  defaultModel: string
  timeout: number
  configured: boolean
  models: string[]
}

export default function Settings() {
  const [activeTab, setActiveTab] = useState<'llm' | 'images' | 'app'>('llm')
  const [llmBackends, setLlmBackends] = useState<BackendConfig[]>([])
  const [imageProviders, setImageProviders] = useState<ProviderConfig[]>([])
  const [health, setHealth] = useState<any>(null)
  const [saving, setSaving] = useState(false)
  const [testing, setTesting] = useState<string | null>(null)

  // Forms
  const [llmForms, setLlmForms] = useState<Record<string, BackendConfig>>({})
  const [imageForms, setImageForms] = useState<Record<string, ProviderConfig>>({})
  const [appSettings, setAppSettings] = useState({
    dataDir: '~/.storywriter',
    logLevel: 'INFO',
    autoSaveInterval: 30,
    maxContextTokens: 8192,
  })

  useEffect(() => {
    loadConfig()
    loadHealth()
  }, [])

  const loadConfig = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/config/llm-backends')
      const data = await res.json()
      const backends: BackendConfig[] = Object.entries(data.backends).map(([name, config]: [string, any]) => ({
        name,
        ...config,
      }))
      setLlmBackends(backends)
      // Initialize forms
      const forms: Record<string, BackendConfig> = {}
      backends.forEach((b) => {
        forms[b.name] = { ...b, apiKey: '', models: [] }
      })
      setLlmForms(forms)
    } catch (e) {
      console.error('Failed to load LLM config:', e)
    }

    try {
      const res = await fetch('http://localhost:8000/api/config/image-providers')
      const data = await res.json()
      const providers: ProviderConfig[] = Object.entries(data.providers).map(([name, config]: [string, any]) => ({
        name,
        ...config,
      }))
      setImageProviders(providers)
      const forms: Record<string, ProviderConfig> = {}
      providers.forEach((p) => {
        forms[p.name] = { ...p, models: [] }
      })
      setImageForms(forms)
    } catch (e) {
      console.error('Failed to load image config:', e)
    }
  }

  const loadHealth = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/config/health')
      const data = await res.json()
      setHealth(data)
    } catch (e) {
      console.error('Failed to load health:', e)
    }
  }

  const testBackend = async (name: string) => {
    setTesting(name)
    try {
      // This would call a test endpoint
      await new Promise(r => setTimeout(r, 1000))
      loadHealth()
    } catch (e) {
      console.error('Test failed:', e)
    } finally {
      setTesting(null)
    }
  }

  const saveSettings = async () => {
    setSaving(true)
    try {
      // TODO: Implement save
      await new Promise(r => setTimeout(r, 500))
      alert('Settings saved (persistence not yet implemented)')
    } catch (e) {
      console.error('Save failed:', e)
    } finally {
      setSaving(false)
    }
  }

  const tabs = [
    { id: 'llm', label: 'LLM Backends', icon: TestTube },
    { id: 'images', label: 'Image Providers', icon: TestTube },
    { id: 'app', label: 'Application', icon: TestTube },
  ]

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <Link to="/" className="inline-flex items-center gap-2 text-surface-600 hover:text-surface-900 mb-2">
          <ChevronLeft className="w-4 h-4" /> Back
        </Link>
        <div>
          <h1 className="text-2xl font-bold">Settings</h1>
          <p className="text-surface-600">Configure AI backends and application settings</p>
        </div>
      </div>

      {/* Health Status */}
      {health && (
        <Card variant="outlined" className={clsx(health.status === 'ok' ? 'border-green-200' : 'border-yellow-200')}>
          <CardContent className="flex items-center justify-between p-4">
            <div className="flex items-center gap-3">
              <div className={clsx('w-3 h-3 rounded-full', health.status === 'ok' ? 'bg-green-500' : 'bg-yellow-500')} />
              <div>
                <p className="font-medium">{health.status === 'ok' ? 'All systems operational' : 'Degraded performance'}</p>
                {health.warning && <p className="text-sm text-surface-600">{health.warning}</p>}
              </div>
            </div>
            <Button variant="ghost" size="sm" onClick={loadHealth} loading={testing !== null}>
              <Loader2 className="w-4 h-4 mr-1" /> Refresh
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Tabs */}
      <div className="flex border-b border-surface-200">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id as any)}
            className={clsx(
              'px-4 py-3 text-sm font-medium border-b-2 transition-colors',
              activeTab === tab.id
                ? 'border-primary-500 text-primary-600'
                : 'border-transparent text-surface-500 hover:text-surface-700 hover:border-surface-300'
            )}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {activeTab === 'llm' && <LLMSettings backends={llmBackends} forms={llmForms} setForms={setLlmForms} testing={testing} onTest={testBackend} health={health} />}
      {activeTab === 'images' && <ImageSettings providers={imageProviders} forms={imageForms} setForms={setImageForms} health={health} />}
      {activeTab === 'app' && <AppSettings settings={appSettings} setSettings={setAppSettings} />}

      {/* Save Button */}
      <div className="flex justify-end pt-4 border-t border-surface-200">
        <Button onClick={saveSettings} loading={saving}>
          <Save className="w-4 h-4 mr-2" /> Save All Settings
        </Button>
      </div>
    </div>
  )
}

function LLMSettings({ backends, forms, setForms, testing, onTest, health }: any) {
  return (
    <div className="space-y-6">
      {backends.map((backend: any) => (
        <Card key={backend.name} variant="hover">
          <CardHeader className="flex flex-row items-center justify-between">
            <div className="flex items-center gap-3">
              <div className={clsx('w-2 h-2 rounded-full', backend.configured ? 'bg-green-500' : 'bg-red-500')} />
              <CardTitle className="text-lg capitalize">{backend.name}</CardTitle>
              {health?.llm_backends?.[backend.name] && (
                <Badge variant={health.llm_backends[backend.name].status === 'ok' ? 'success' : 'danger'}>
                  {health.llm_backends[backend.name].status === 'ok' ? 'Connected' : 'Error'}
                </Badge>
              )}
            </div>
            <Button variant="ghost" size="sm" onClick={() => onTest(backend.name)} loading={testing === backend.name} disabled={!backend.configured}>
              <TestTube className="w-4 h-4 mr-1" /> Test
            </Button>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <Input
                label="Base URL"
                value={forms[backend.name]?.baseUrl || ''}
                onChange={(e) => setForms((f: any) => ({ ...f, [backend.name]: { ...f[backend.name], baseUrl: e.target.value } }))}
                placeholder="http://localhost:11434/v1"
              />
              <Input
                label="Default Model"
                value={forms[backend.name]?.defaultModel || ''}
                onChange={(e) => setForms((f: any) => ({ ...f, [backend.name]: { ...f[backend.name], defaultModel: e.target.value } }))}
                placeholder="llama3.1:8b"
              />
              <Input
                label="API Key"
                type="password"
                value={forms[backend.name]?.apiKey || ''}
                onChange={(e) => setForms((f: any) => ({ ...f, [backend.name]: { ...f[backend.name], apiKey: e.target.value } }))}
                placeholder="Optional"
              />
              <Input
                label="Timeout (seconds)"
                type="number"
                value={forms[backend.name]?.timeout || 120}
                onChange={(e) => setForms((f: any) => ({ ...f, [backend.name]: { ...f[backend.name], timeout: Number(e.target.value) } }))}
              />
            </div>

            {forms[backend.name]?.models?.length > 0 && (
              <div>
                <h4 className="font-medium mb-2">Available Models</h4>
                <div className="flex flex-wrap gap-2">
                  {forms[backend.name].models.map((m: string) => (
                    <Badge key={m} variant="outline">{m}</Badge>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      ))}
    </div>
  )
}

function ImageSettings({ providers, forms, setForms, health }: any) {
  return (
    <div className="space-y-6">
      {providers.map((provider: any) => (
        <Card key={provider.name} variant="hover">
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className={clsx('w-2 h-2 rounded-full', provider.configured ? 'bg-green-500' : 'bg-red-500')} />
              <CardTitle className="text-lg capitalize">{provider.name}</CardTitle>
              {health?.image_providers?.[provider.name] && (
                <Badge variant={health.image_providers[provider.name].status === 'ok' ? 'success' : 'danger'}>
                  {health.image_providers[provider.name].status === 'ok' ? 'Connected' : 'Error'}
                </Badge>
              )}
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              {provider.name === 'local_sd' ? (
                <>
                  <Input
                    label="Model Path"
                    value={forms[provider.name]?.modelPath || ''}
                    onChange={(e) => setForms((f: any) => ({ ...f, [provider.name]: { ...f[provider.name], modelPath: e.target.value } }))}
                    placeholder="~/.storywriter/models/sdxl"
                  />
                  <Input
                    label="Device"
                    type="select"
                    value={forms[provider.name]?.device || 'cuda'}
                    onChange={(e) => setForms((f: any) => ({ ...f, [provider.name]: { ...f[provider.name], device: e.target.value } }))}
                    options={['cuda', 'mps', 'cpu'].map(v => ({ value: v, label: v.toUpperCase() }))}
                  />
                </>
              ) : (
                <>
                  <Input
                    label="Base URL"
                    value={forms[provider.name]?.baseUrl || ''}
                    onChange={(e) => setForms((f: any) => ({ ...f, [provider.name]: { ...f[provider.name], baseUrl: e.target.value } }))}
                    placeholder={provider.name === 'automatic1111' ? 'http://localhost:7860' : 'http://localhost:8188'}
                  />
                  <Input
                    label="Default Model"
                    value={forms[provider.name]?.defaultModel || ''}
                    onChange={(e) => setForms((f: any) => ({ ...f, [provider.name]: { ...f[provider.name], defaultModel: e.target.value } }))}
                    placeholder={provider.name === 'automatic1111' ? 'sd_xl_base_1.0' : ''}
                  />
                </>
              )}
              {provider.name === 'comfyui' && (
                <Input
                  label="Workflow File"
                  value={forms[provider.name]?.workflowFile || ''}
                  onChange={(e) => setForms((f: any) => ({ ...f, [provider.name]: { ...f[provider.name], workflowFile: e.target.value } }))}
                  placeholder="workflows/txt2img.json"
                />
              )}
              <Input
                label="Timeout (seconds)"
                type="number"
                value={forms[provider.name]?.timeout || 300}
                onChange={(e) => setForms((f: any) => ({ ...f, [provider.name]: { ...f[provider.name], timeout: Number(e.target.value) } }))}
              />
            </div>

            {forms[provider.name]?.models?.length > 0 && (
              <div>
                <h4 className="font-medium mb-2">Available Models</h4>
                <div className="flex flex-wrap gap-2">
                  {forms[provider.name].models.map((m: string) => (
                    <Badge key={m} variant="outline">{m}</Badge>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      ))}
    </div>
  )
}

function AppSettings({ settings, setSettings }: any) {
  return (
    <div className="space-y-6">
      <Card variant="hover">
        <CardHeader>
          <CardTitle>Data & Storage</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <Input
            label="Data Directory"
            value={settings.dataDir}
            onChange={(e) => setSettings((s: any) => ({ ...s, dataDir: e.target.value }))}
            placeholder="~/.storywriter"
          />
        </CardContent>
      </Card>

      <Card variant="hover">
        <CardHeader>
          <CardTitle>Logging</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <Input
            label="Log Level"
            type="select"
            value={settings.logLevel}
            onChange={(e) => setSettings((s: any) => ({ ...s, logLevel: e.target.value }))}
            options={['DEBUG', 'INFO', 'WARNING', 'ERROR'].map(v => ({ value: v, label: v }))}
          />
        </CardContent>
      </Card>

      <Card variant="hover">
        <CardHeader>
          <CardTitle>Auto-save</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <Input
            label="Interval (seconds)"
            type="number"
            value={settings.autoSaveInterval}
            onChange={(e) => setSettings((s: any) => ({ ...s, autoSaveInterval: Number(e.target.value) }))}
            min={10}
            max={300}
          />
        </CardContent>
      </Card>

      <Card variant="hover">
        <CardHeader>
          <CardTitle>Context Window</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <Input
            label="Max Context Tokens"
            type="number"
            value={settings.maxContextTokens}
            onChange={(e) => setSettings((s: any) => ({ ...s, maxContextTokens: Number(e.target.value) }))}
            min={1024}
            max={32768}
            step={1024}
          />
        </CardContent>
      </Card>
    </div>
  )
}