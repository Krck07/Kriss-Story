import { useState, useEffect, useRef } from 'react'
import { useParams, Link } from 'react-router-dom'
import { Image, Search, Filter, Download, Trash2, Plus, ChevronLeft } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Input, Textarea } from '../components/ui/Input'
import { Badge } from '../components/ui/Badge'
import { clsx } from 'clsx'

interface GalleryImage {
  filename: string
  url: string
  prompt: string
  trigger: string
  created: number
  size: number
}

const triggers = ['All', 'Location Change', 'Major Event', 'Character Intro', 'Player Request']

export default function Gallery() {
  const { storyId } = useParams<{ storyId: string }>()
  const [images, setImages] = useState<GalleryImage[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [triggerFilter, setTriggerFilter] = useState('All')
  const [showGenerate, setShowGenerate] = useState(false)
  const [prompt, setPrompt] = useState('')

  useEffect(() => {
    loadImages()
  }, [storyId])

  const loadImages = async () => {
    try {
      const res = await fetch(`http://localhost:8000/api/stories/${storyId}/images`)
      const data = await res.json()
      setImages(data)
    } catch (e) {
      console.error('Failed to load images:', e)
    } finally {
      setLoading(false)
    }
  }

  const handleGenerate = async () => {
    if (!prompt.trim()) return
    try {
      const res = await fetch(`http://localhost:8000/api/stories/${storyId}/images/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt, trigger: 'player_request' }),
      })
      const data = await res.json()
      setImages((prev) => [{
        filename: data.filename,
        url: data.url,
        prompt,
        trigger: 'Player Request',
        created: Date.now(),
        size: 0,
      }, ...prev])
      setPrompt('')
      setShowGenerate(false)
    } catch (e) {
      console.error('Failed to generate image:', e)
    }
  }

  const deleteImage = async (filename: string) => {
    if (!confirm('Delete this image?')) return
    try {
      await fetch(`http://localhost:8000/api/stories/${storyId}/images/${filename}`, {
        method: 'DELETE',
      })
      setImages((prev) => prev.filter((img) => img.filename !== filename))
    } catch (e) {
      console.error('Failed to delete image:', e)
    }
  }

  const filteredImages = images.filter((img) => {
    const matchesSearch = search === '' || img.prompt.toLowerCase().includes(search.toLowerCase())
    const matchesTrigger = triggerFilter === 'All' || img.trigger === triggerFilter
    return matchesSearch && matchesTrigger
  })

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <Link to={`/play/${storyId}`} className="inline-flex items-center gap-2 text-surface-600 hover:text-surface-900 mb-2">
            <ChevronLeft className="w-4 h-4" /> Back to Story
          </Link>
          <h1 className="text-2xl font-bold">Image Gallery</h1>
          <p className="text-surface-600">{filteredImages.length} images</p>
        </div>
        <Button onClick={() => setShowGenerate(true)}>
          <Plus className="w-4 h-4" /> Generate
        </Button>
      </div>

      {/* Toolbar */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="flex-1 max-w-md">
          <Input
            placeholder="Search prompts..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          value={triggerFilter}
          onChange={(e) => setTriggerFilter(e.target.value)}
          className="input max-w-xs"
        >
          {triggers.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      {/* Generate Dialog */}
      {showGenerate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <Card className="w-full max-w-md animate-in">
            <CardHeader>
              <CardTitle>Generate Image</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <Textarea
                label="Prompt"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="A fantasy landscape with ancient ruins, golden hour lighting..."
                rows={4}
              />
              <div className="flex justify-end gap-2">
                <Button variant="secondary" onClick={() => setShowGenerate(false)}>Cancel</Button>
                <Button onClick={handleGenerate} disabled={!prompt.trim()}>Generate</Button>
              </div>
            </CardContent>
            </Card>
        </div>
      )}

      {/* Grid */}
      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {[...Array(8)].map((_, i) => (
            <ImageSkeleton key={i} />
          ))}
        </div>
      ) : filteredImages.length === 0 ? (
        <Card className="text-center py-16">
          <CardContent>
            <Image className="w-16 h-16 text-surface-300 mx-auto mb-4" />
            <h3 className="text-lg font-semibold mb-2">No images found</h3>
            <p className="text-surface-600 mb-6">Generate your first image or adjust filters.</p>
            <Button onClick={() => setShowGenerate(true)}>
              <Plus className="w-4 h-4 mr-2" /> Generate Image
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {filteredImages.map((img) => (
            <ImageCard key={img.filename} image={img} onDelete={deleteImage} />
          ))}
        </div>
      )}
    </div>
  )
}

function ImageCard({ image, onDelete }: { image: GalleryImage; onDelete: (filename: string) => void }) {
  return (
    <Card variant="hover" className="group relative overflow-hidden">
      <div className="aspect-video bg-surface-100 relative overflow-hidden">
        <img
          src={image.url}
          alt={image.prompt}
          className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
          loading="lazy"
        />
        <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center gap-2">
          <Button variant="ghost" size="sm" className="bg-white" onClick={(e) => { e.stopPropagation(); window.open(image.url, '_blank') }}>
            <Download className="w-4 h-4" />
          </Button>
          <Button variant="ghost" size="sm" className="bg-white" onClick={(e) => { e.stopPropagation(); onDelete(image.filename) }}>
            <Trash2 className="w-4 h-4 text-red-500" />
          </Button>
        </div>
        <div className="absolute bottom-0 left-0 right-0 p-2 bg-gradient-to-t from-black/70 to-transparent">
          <Badge variant="outline" className="text-xs">{image.trigger}</Badge>
        </div>
      </div>
      <CardContent className="p-3 pt-2">
        <p className="text-sm text-surface-600 line-clamp-2">{image.prompt}</p>
        <p className="text-xs text-surface-400 mt-1">{new Date(image.created).toLocaleDateString()}</p>
      </CardContent>
    </Card>
  )
}

function ImageSkeleton() {
  return (
    <Card variant="hover" className="overflow-hidden">
      <div className="aspect-video bg-surface-200 animate-pulse" />
      <CardContent className="p-3 pt-2 space-y-2">
        <div className="h-4 bg-surface-200 rounded animate-pulse w-3/4" />
        <div className="h-4 bg-surface-200 rounded animate-pulse w-1/2" />
        <div className="h-3 bg-surface-200 rounded animate-pulse w-1/4" />
      </CardContent>
    </Card>
  )
}