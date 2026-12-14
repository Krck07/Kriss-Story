import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ChevronLeft, ChevronRight, Check, Sparkles, Globe, User, Target, Settings, Loader2 } from 'lucide-react'
import { Card, CardContent } from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Input, Textarea } from '../components/ui/Input'
import { Badge } from '../components/ui/Badge'
import { clsx } from 'clsx'

const steps = [
  { id: 1, title: 'Concept & Genre', icon: Sparkles, desc: 'Choose genre, tone, and premise' },
  { id: 2, title: 'World Foundation', icon: Globe, desc: 'Build your world and factions' },
  { id: 3, title: 'Protagonist', icon: User, desc: 'Create your main character' },
  { id: 4, title: 'Narrative Seeds', icon: Target, desc: 'Plant story hooks and conflicts' },
  { id: 5, title: 'AI Configuration', icon: Settings, desc: 'Configure narrator style' },
  { id: 6, title: 'Review & Create', icon: Check, desc: 'Review and generate opening' },
]

const genres = [
  { id: 'fantasy', name: 'Fantasy', desc: 'Magic, mythical creatures, epic quests' },
  { id: 'sci_fi', name: 'Science Fiction', desc: 'Future tech, space exploration' },
  { id: 'horror', name: 'Horror', desc: 'Fear, dread, the unknown' },
  { id: 'mystery', name: 'Mystery', desc: 'Puzzles, secrets, investigation' },
  { id: 'romance', name: 'Romance', desc: 'Love, relationships, emotional journeys' },
  { id: 'custom', name: 'Custom', desc: 'Create your own blend' },
]

const proseStyles = ['Literary', 'Cinematic', 'Conversational', 'Minimalist', 'Atmospheric']
const dialogueStyles = ['Realistic', 'Stylized', 'Minimal', 'Verbose']
const pacingOptions = ['Slow Burn', 'Balanced', 'Fast']
const boundaryLevels = ['None', 'Mild', 'Moderate', 'Explicit']

export default function Wizard() {
  const navigate = useNavigate()
  const [currentStep, setCurrentStep] = useState(1)
  const [formData, setFormData] = useState({
    genre: 'fantasy',
    tone: { gritty: 30, serious: 40 },
    premise: '',
    targetLength: 'novella',
    world: { name: '', cosmology: '', magicSystem: 'soft', techLevel: 'medieval', factions: [] },
    protagonist: { name: '', archetype: '', background: '', motivation: '', flaw: '', appearance: '' },
    companions: [],
    seeds: { inciting: [], goals: [], antagonists: [] },
    prompt: { prose: 'Literary', dialogue: 'Realistic', pacing: 'Balanced', boundaries: { violence: 'Moderate', romance: 'Mild', horror: 'Mild' }, custom: '' },
  })
  const [submitting, setSubmitting] = useState(false)

  const updateField = (path: string, value: any) => {
    setFormData((prev) => {
      const next = JSON.parse(JSON.stringify(prev))
      const keys = path.split('.')
      let obj = next
      for (let i = 0; i < keys.length - 1; i++) {
        obj = obj[keys[i]]
      }
      obj[keys[keys.length - 1]] = value
      return next
    })
  }

  const goNext = async () => {
    if (currentStep === 6) {
      setSubmitting(true)
      await new Promise(r => setTimeout(r, 1000)) // Simulate API call
      setSubmitting(false)
      navigate('/play/new-story-id')
    } else {
      setCurrentStep((s) => s + 1)
    }
  }

  const goBack = () => setCurrentStep((s) => s - 1)

  const renderStep = () => {
    switch (currentStep) {
      case 1: return <Step1 data={formData} onChange={updateField} />
      case 2: return <Step2 data={formData.world} onChange={(v) => updateField('world', v)} />
      case 3: return <Step3 data={formData.protagonist} onChange={(v) => updateField('protagonist', v)} companions={formData.companions} onCompanionsChange={(c) => updateField('companions', c)} />
      case 4: return <Step4 data={formData.seeds} onChange={(v) => updateField('seeds', v)} />
      case 5: return <Step5 data={formData.prompt} onChange={(v) => updateField('prompt', v)} />
      case 6: return <Step6 data={formData} />
      default: return null
    }
  }

  return (
    <div className="max-w-4xl mx-auto">
      {/* Progress */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          {steps.map((step, i) => (
            <div key={step.id} className="flex items-center">
              <div className={clsx(
                'w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium transition-all',
                i + 1 < currentStep ? 'bg-primary-600 text-white' :
                i + 1 === currentStep ? 'bg-primary-600 text-white' :
                'bg-surface-200 text-surface-500'
              )}>
                {i + 1 < currentStep ? <Check className="w-4 h-4" /> : step.icon}
              </div>
              {i < steps.length - 1 && (
                <div className={clsx(
                  'w-16 h-0.5 mx-2',
                  i + 1 < currentStep ? 'bg-primary-600' : 'bg-surface-200'
                )} />
              )}
            </div>
          ))}
        </div>
        <p className="text-center text-surface-600">
          Step {currentStep} of {steps.length}: {steps[currentStep - 1].title}
        </p>
      </div>

      {/* Step Content */}
      <Card className="animate-in">
        <CardContent className="pt-6">
          {renderStep()}
        </CardContent>
      </Card>

      {/* Navigation */}
      <div className="flex justify-between mt-6">
        <Button variant="ghost" onClick={goBack} disabled={currentStep === 1}>
          <ChevronLeft className="w-4 h-4" /> Back
        </Button>
        <Button onClick={goNext} disabled={submitting} loading={submitting}>
          {currentStep === 6 ? 'Create Story' : 'Next'}
          <ChevronRight className="w-4 h-4" />
        </Button>
      </div>
    </div>
  )
}

// Step Components
function Step1({ data, onChange }: any) {
  return (
    <div className="space-y-6">
      <div>
        <label className="label">Genre</label>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
          {genres.map((g) => (
            <button
              key={g.id}
              onClick={() => onChange('genre', g.id)}
              className={clsx(
                'p-4 rounded-lg border-2 text-left transition-colors',
                data.genre === g.id
                  ? 'border-primary-500 bg-primary-50'
                  : 'border-surface-200 hover:border-surface-300'
              )}
            >
              <h4 className="font-medium">{g.name}</h4>
              <p className="text-sm text-surface-500 mt-1">{g.desc}</p>
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div>
          <label className="label">Tone: Gritty ↔ Heroic</label>
          <input
            type="range" min="0" max="100"
            value={data.tone.gritty}
            onChange={(e) => onChange('tone', { ...data.tone, gritty: Number(e.target.value) })}
            className="w-full"
          />
        </div>
        <div>
          <label className="label">Tone: Serious ↔ Lighthearted</label>
          <input
            type="range" min="0" max="100"
            value={data.tone.serious}
            onChange={(e) => onChange('tone', { ...data.tone, serious: Number(e.target.value) })}
            className="w-full"
          />
        </div>
      </div>

      <Textarea
        label="Setting Premise"
        value={data.premise}
        onChange={(e) => onChange('premise', e.target.value)}
        placeholder="Describe your setting in 1-2 paragraphs..."
        rows={4}
      />

      <Input
        label="Target Length"
        type="select"
        value={data.targetLength}
        onChange={(e) => onChange('targetLength', e.target.value)}
        options={[
          { value: 'short_story', label: 'Short Story' },
          { value: 'novella', label: 'Novella' },
          { value: 'campaign', label: 'Campaign' },
        ]}
      />
    </div>
  )
}

function Step2({ data, onChange }: any) {
  return (
    <div className="space-y-6">
      <Input label="World Name" value={data.name} onChange={(e) => onChange({ ...data, name: e.target.value })} placeholder="Enter world name..." />
      <Textarea label="Cosmology / Origin" value={data.cosmology} onChange={(e) => onChange({ ...data, cosmology: e.target.value })} placeholder="How did the world come to be?" rows={3} />
      <div className="grid gap-4 md:grid-cols-2">
        <Input label="Magic System" type="select" value={data.magicSystem} onChange={(e) => onChange({ ...data, magicSystem: e.target.value })} options={['hard', 'soft', 'none', 'tech'].map(v => ({ value: v, label: v.charAt(0).toUpperCase() + v.slice(1) }))} />
        <Input label="Technology Level" type="select" value={data.techLevel} onChange={(e) => onChange({ ...data, techLevel: e.target.value })} options={['stone_age', 'medieval', 'renaissance', 'industrial', 'modern', 'sci_fi'].map(v => ({ value: v, label: v.replace('_', ' ') }))} />
      </div>
      <div>
        <label className="label flex justify-between">Key Factions</label>
        {data.factions.map((f: string, i: number) => (
          <div key={i} className="flex gap-2 mt-2">
            <Input value={f} onChange={(e) => { const arr = [...data.factions]; arr[i] = e.target.value; onChange({ ...data, factions: arr }) }} placeholder="Faction name" />
            <Button variant="ghost" size="sm" onClick={() => { const arr = data.factions.filter((_: string, j: number) => j !== i); onChange({ ...data, factions: arr }) }}>×</Button>
          </div>
        ))}
        <Button variant="secondary" size="sm" onClick={() => onChange({ ...data, factions: [...data.factions, ''] })}>Add Faction</Button>
      </div>
    </div>
  )
}

function Step3({ data, onChange, companions, onCompanionsChange }: any) {
  return (
    <div className="space-y-6">
      <Input label="Name" value={data.name} onChange={(e) => onChange({ ...data, name: e.target.value })} placeholder="Character name" />
      <Input label="Archetype" value={data.archetype} onChange={(e) => onChange({ ...data, archetype: e.target.value })} placeholder="e.g., Reluctant Hero" />
      <Textarea label="Background" value={data.background} onChange={(e) => onChange({ ...data, background: e.target.value })} placeholder="Character background..." rows={3} />
      <Input label="Motivation" value={data.motivation} onChange={(e) => onChange({ ...data, motivation: e.target.value })} placeholder="What drives them?" />
      <Input label="Flaw" value={data.flaw} onChange={(e) => onChange({ ...data, flaw: e.target.value })} placeholder="Their greatest flaw..." />
      <Input label="Appearance" value={data.appearance} onChange={(e) => onChange({ ...data, appearance: e.target.value })} placeholder="Physical description..." />

      <div>
        <label className="label flex justify-between">Companions (max 3)</label>
        {companions.map((c: string, i: number) => (
          <div key={i} className="flex gap-2 mt-2">
            <Input value={c} onChange={(e) => { const arr = [...companions]; arr[i] = e.target.value; onCompanionsChange(arr) }} placeholder="Companion name" />
            <Button variant="ghost" size="sm" onClick={() => { const arr = companions.filter((_: string, j: number) => j !== i); onCompanionsChange(arr) }}>×</Button>
          </div>
        ))}
        {companions.length < 3 && (
          <Button variant="secondary" size="sm" onClick={() => onCompanionsChange([...companions, ''])}>Add Companion</Button>
        )}
      </div>
    </div>
  )
}

function Step4({ data, onChange }: any) {
  return (
    <div className="space-y-6">
      {['inciting', 'goals', 'antagonists'].map((key) => (
        <div key={key}>
          <label className="label flex justify-between">
            {key === 'inciting' ? 'Inciting Incidents (3-5)' : key === 'goals' ? 'Long-term Goals (2-3)' : 'Potential Antagonists (2-3)'}
          </label>
          {data[key].map((item: string, i: number) => (
            <div key={i} className="flex gap-2 mt-2">
              <Input value={item} onChange={(e) => { const arr = [...data[key]]; arr[i] = e.target.value; onChange({ ...data, [key]: arr }) }} placeholder={key === 'inciting' ? 'Inciting incident...' : key === 'goals' ? 'Long-term goal...' : 'Antagonist...'} />
              <Button variant="ghost" size="sm" onClick={() => { const arr = data[key].filter((_: string, j: number) => j !== i); onChange({ ...data, [key]: arr }) }}>×</Button>
            </div>
          ))}
          <Button variant="secondary" size="sm" onClick={() => onChange({ ...data, [key]: [...data[key], ''] })}>Add {key.slice(0, -1)}</Button>
        </div>
      ))}
    </div>
  )
}

function Step5({ data, onChange }: any) {
  return (
    <div className="space-y-6">
      <Input label="Prose Style" type="select" value={data.prose} onChange={(e) => onChange({ ...data, prose: e.target.value })} options={proseStyles.map(v => ({ value: v, label: v }))} />
      <Input label="Dialogue Style" type="select" value={data.dialogue} onChange={(e) => onChange({ ...data, dialogue: e.target.value })} options={dialogueStyles.map(v => ({ value: v, label: v }))} />
      <Input label="Pacing" type="select" value={data.pacing} onChange={(e) => onChange({ ...data, pacing: e.target.value })} options={pacingOptions.map(v => ({ value: v, label: v }))} />
      <div className="grid gap-4 md:grid-cols-3">
        <Input label="Violence" type="select" value={data.boundaries.violence} onChange={(e) => onChange({ ...data, boundaries: { ...data.boundaries, violence: e.target.value } })} options={boundaryLevels.map(v => ({ value: v, label: v }))} />
        <Input label="Romance" type="select" value={data.boundaries.romance} onChange={(e) => onChange({ ...data, boundaries: { ...data.boundaries, romance: e.target.value } })} options={boundaryLevels.map(v => ({ value: v, label: v }))} />
        <Input label="Horror" type="select" value={data.boundaries.horror} onChange={(e) => onChange({ ...data, boundaries: { ...data.boundaries, horror: e.target.value } })} options={boundaryLevels.map(v => ({ value: v, label: v }))} />
      </div>
      <Textarea label="Custom Instructions" value={data.custom} onChange={(e) => onChange({ ...data, custom: e.target.value })} placeholder="Any special instructions for the narrator..." rows={3} />
    </div>
  )
}

function Step6({ data }: any) {
  return (
    <div className="space-y-4">
      <h3 className="font-semibold">Review Your Story Configuration</h3>
      <div className="bg-surface-50 rounded-lg p-4 font-mono text-sm max-h-96 overflow-auto">
        <pre>{JSON.stringify(data, null, 2)}</pre>
      </div>
    </div>
  )
}