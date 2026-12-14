import { Link } from 'react-router-dom'
import { useAppStore } from '../store/appStore'
import { BookOpen, Plus, Sparkles, Settings, ChevronRight, Image } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card'
import { Button } from '../components/ui/Button'

export default function Home() {
  const { stories } = useAppStore()

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      {/* Hero */}
      <section className="text-center py-12 lg:py-16">
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary-50 text-primary-700 text-sm font-medium mb-6">
          <Sparkles className="w-4 h-4" />
          <span>StoryWriter v0.1.0</span>
        </div>
        <h1 className="text-4xl lg:text-6xl font-bold text-surface-900 mb-4 tracking-tight">
          Interactive Storytelling with Local AI
        </h1>
        <p className="text-lg lg:text-xl text-surface-600 max-w-2xl mx-auto mb-8">
          Create immersive interactive stories powered by local LLMs. Generate images, track world state, and explore branching narratives — all running on your machine.
        </p>
        <div className="flex flex-col sm:flex-row gap-4 justify-center">
          <Link to="/wizard">
            <Button size="lg" className="w-full sm:w-auto">
              <Plus className="w-5 h-5" />
              Create New Story
            </Button>
          </Link>
          <Link to="/settings">
            <Button variant="secondary" size="lg" className="w-full sm:w-auto">
              <Settings className="w-5 h-5" />
              Configure AI
            </Button>
          </Link>
        </div>
      </section>

      {/* Features */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card variant="hover">
          <CardContent className="pt-6">
            <div className="w-12 h-12 rounded-lg bg-primary-100 flex items-center justify-center mb-4">
              <Sparkles className="w-6 h-6 text-primary-600" />
            </div>
            <h3 className="text-lg font-semibold mb-2">Local AI Powered</h3>
            <p className="text-surface-600">Runs entirely on your machine with Ollama, LM Studio, or any OpenAI-compatible endpoint. Your stories stay private.</p>
          </CardContent>
        </Card>

        <Card variant="hover">
          <CardContent className="pt-6">
            <div className="w-12 h-12 rounded-lg bg-green-100 flex items-center justify-center mb-4">
              <Image className="w-6 h-6 text-green-600" />
            </div>
            <h3 className="text-lg font-semibold mb-2">Image Generation</h3>
            <p className="text-surface-600">Generate scene illustrations with Stable Diffusion (Automatic1111, ComfyUI) or local pipelines. Automatic on location changes.</p>
          </CardContent>
        </Card>

        <Card variant="hover">
          <CardContent className="pt-6">
            <div className="w-12 h-12 rounded-lg bg-purple-100 flex items-center justify-center mb-4">
              <BookOpen className="w-6 h-6 text-purple-600" />
            </div>
            <h3 className="text-lg font-semibold mb-2">Persistent World State</h3>
            <p className="text-surface-600">Hybrid memory system tracks entities, relationships, and narrative history. The AI remembers what matters.</p>
          </CardContent>
        </Card>
      </section>

      {/* Recent Stories */}
      <section>
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-2xl font-bold">Your Stories</h2>
          <Link to="/wizard">
            <Button variant="secondary" size="sm">
              <Plus className="w-4 h-4" />
              New Story
            </Button>
          </Link>
        </div>

        {stories.length === 0 ? (
          <Card className="text-center py-12">
            <CardContent>
              <BookOpen className="w-16 h-16 text-surface-300 mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">No stories yet</h3>
              <p className="text-surface-600 mb-6">Create your first interactive story and start your adventure.</p>
              <Link to="/wizard">
                <Button>
                  <Plus className="w-4 h-4 mr-2" />
                  Create Story
                </Button>
              </Link>
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {stories.map((story) => (
              <Link key={story.id} to={`/play/${story.id}`}>
                <Card variant="hover" className="h-full">
                  <CardContent className="pt-6">
                    <div className="flex items-start justify-between mb-3">
                      <span className="badge-primary">{story.genre}</span>
                      <span className="text-xs text-surface-500">
                        {new Date(story.updatedAt).toLocaleDateString()}
                      </span>
                    </div>
                    <CardTitle className="mb-2">{story.title}</CardTitle>
                    <p className="text-sm text-surface-600 line-clamp-2">
                      Continue your adventure...
                    </p>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}