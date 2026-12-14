import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ChevronLeft, Search, Filter, Globe, User, Package, Users, Calendar, Lightbulb, Plus } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Input } from '../components/ui/Input'
import { Badge } from '../components/ui/Badge'
import { clsx } from 'clsx'

interface Entity {
  id: string
  type: string
  name: string
  aliases: string[]
  properties: Record<string, any>
  relationships: Array<{ target_id: string; type: string }>
}

const entityTypes = ['All', 'Location', 'Character', 'Item', 'Faction', 'Event', 'Concept']
const typeIcons: Record<string, any> = {
  Location: Globe,
  Character: User,
  Item: Package,
  Faction: Users,
  Event: Calendar,
  Concept: Lightbulb,
}

export default function World() {
  const { storyId } = useParams<{ storyId: string }>()
  const [entities, setEntities] = useState<Entity[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState('All')
  const [selectedEntity, setSelectedEntity] = useState<Entity | null>(null)

  useEffect(() => {
    loadEntities()
  }, [storyId])

  const loadEntities = async () => {
    try {
      const res = await fetch(`http://localhost:8000/api/stories/${storyId}/world/entities`)
      const data = await res.json()
      setEntities(data)
    } catch (e) {
      console.error('Failed to load entities:', e)
    } finally {
      setLoading(false)
    }
  }

  const filteredEntities = entities.filter((e) => {
    const matchesSearch = search === '' || e.name.toLowerCase().includes(search.toLowerCase())
    const matchesType = typeFilter === 'All' || e.type === typeFilter.toLowerCase()
    return matchesSearch && matchesType
  })

  const groupedEntities = filteredEntities.reduce((acc, entity) => {
    const type = entity.type.charAt(0).toUpperCase() + entity.type.slice(1)
    if (!acc[type]) acc[type] = []
    acc[type].push(entity)
    return acc
  }, {} as Record<string, Entity[]>)

  return (
    <div className="max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <Link to={`/play/${storyId}`} className="inline-flex items-center gap-2 text-surface-600 hover:text-surface-900 mb-2">
            <ChevronLeft className="w-4 h-4" /> Back to Story
          </Link>
          <h1 className="text-2xl font-bold">World Browser</h1>
          <p className="text-surface-600">{entities.length} entities</p>
        </div>
        <Button variant="secondary">
          <Plus className="w-4 h-4 mr-2" /> Add Entity
        </Button>
      </div>

      {/* Toolbar */}
      <div className="flex flex-col sm:flex-row gap-4 mb-6">
        <div className="flex-1 max-w-md">
          <Input
            placeholder="Search entities..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="input max-w-xs"
        >
          {entityTypes.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      {/* Content */}
      <div className="grid lg:grid-cols-4 gap-6">
        {/* Entity List */}
        <div className="lg:col-span-1">
          <Card className="h-full">
            <CardHeader className="pb-3">
              <CardTitle className="text-lg">Entities</CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              {loading ? (
                <div className="p-4 space-y-3">
                  {[...Array(8)].map((_, i) => (
                    <div key={i} className="h-12 bg-surface-100 animate-pulse rounded" />
                  ))}
                </div>
              ) : Object.keys(groupedEntities).length === 0 ? (
                <div className="p-8 text-center text-surface-500">
                  No entities found
                </div>
              ) : (
                <div className="max-h-[600px] overflow-y-auto">
                  {Object.entries(groupedEntities).map(([type, entities]) => (
                    <div key={type} className="border-t border-surface-100 first:border-0">
                      <div className="px-4 py-2 bg-surface-50 font-medium text-sm text-surface-600 flex items-center gap-2">
                        {(() => { const Icon = typeIcons[type]; return Icon ? <Icon className="w-4 h-4" /> : null; })()}
                        {type} ({entities.length})
                      </div>
                      {entities.map((entity) => (
                        <button
                          key={entity.id}
                          onClick={() => setSelectedEntity(entity)}
                          className={clsx(
                            'w-full px-4 py-3 text-left hover:bg-surface-50 transition-colors border-b border-surface-100 last:border-0 flex items-center gap-3',
                            selectedEntity?.id === entity.id && 'bg-primary-50 border-l-2 border-primary-500'
                          )}
                        >
                          {(() => { const Icon = typeIcons[type.charAt(0).toUpperCase() + type.slice(1)]; return Icon ? <Icon className="w-5 h-5 text-surface-400 flex-shrink-0" /> : null; })()}
                          <div className="flex-1 min-w-0">
                            <p className="font-medium text-sm truncate">{entity.name}</p>
                            {entity.aliases.length > 0 && (
                              <p className="text-xs text-surface-500 truncate">aka {entity.aliases.join(', ')}</p>
                            )}
                          </div>
                        </button>
                      ))}
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Detail View */}
        <div className="lg:col-span-3">
          {selectedEntity ? (
            <EntityDetail entity={selectedEntity} onClose={() => setSelectedEntity(null)} />
          ) : (
            <Card className="h-[600px] flex items-center justify-center">
              <CardContent className="text-center">
                <Globe className="w-16 h-16 text-surface-300 mx-auto mb-4" />
                <h3 className="text-lg font-semibold mb-2">Select an entity</h3>
                <p className="text-surface-500">Click on an entity from the list to view details</p>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}

function EntityDetail({ entity, onClose }: { entity: Entity; onClose: () => void }) {
  const Icon = typeIcons[entity.type.charAt(0).toUpperCase() + entity.type.slice(1)] || Lightbulb

  return (
    <Card className="h-[600px] flex flex-col">
      <CardHeader className="flex items-center justify-between pb-3">
        <div className="flex items-center gap-3">
          <button onClick={onClose} className="p-1 rounded hover:bg-surface-100">
            <ChevronLeft className="w-5 h-5" />
          </button>
          <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center">
            <Icon className="w-6 h-6 text-primary-600" />
          </div>
          <div>
            <h3 className="font-semibold">{entity.name}</h3>
            <Badge variant="primary" className="text-xs">{entity.type}</Badge>
          </div>
        </div>
      </CardHeader>
      <CardContent className="flex-1 overflow-y-auto space-y-6">
        {/* Properties */}
        <div>
          <h4 className="font-medium mb-3">Properties</h4>
          <div className="grid gap-2 sm:grid-cols-2">
            {Object.entries(entity.properties).map(([key, value]) => (
              <div key={key} className="bg-surface-50 rounded-lg p-3">
                <p className="text-xs text-surface-500 uppercase tracking-wide">{key}</p>
                <p className="text-sm font-medium">{typeof value === 'object' ? JSON.stringify(value) : value}</p>
              </div>
            ))}
            {Object.keys(entity.properties).length === 0 && (
              <p className="text-surface-500 text-sm">No properties</p>
            )}
          </div>
        </div>

        {/* Relationships */}
        <div>
          <h4 className="font-medium mb-3">Relationships ({entity.relationships.length})</h4>
          {entity.relationships.length > 0 ? (
            <div className="space-y-2">
              {entity.relationships.map((rel, i) => (
                <div key={i} className="flex items-center gap-3 p-3 bg-surface-50 rounded-lg">
                  <Badge variant="outline" className="text-xs">{rel.type.replace('_', ' ')}</Badge>
                  <span className="font-medium text-sm">{rel.target_id.slice(0, 8)}...</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-surface-500 text-sm">No relationships</p>
          )}
        </div>

        {/* Aliases */}
        {entity.aliases.length > 0 && (
          <div>
            <h4 className="font-medium mb-3">Aliases</h4>
            <div className="flex flex-wrap gap-2">
              {entity.aliases.map((alias, i) => (
                <Badge key={i} variant="outline">{alias}</Badge>
              ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}