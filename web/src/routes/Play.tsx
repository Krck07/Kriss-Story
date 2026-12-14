import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Send, ChevronLeft, Image, Settings, RotateCcw, Trash2, Copy, Download } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card'
import { Button } from '../components/ui/Button'
import { Input } from '../components/ui/Input'
import { Badge } from '../components/ui/Badge'
import { useWebSocket } from '../hooks/useWebSocket'
import { useAppStore } from '../store/appStore'
import { clsx } from 'clsx'

interface Message {
  id: string
  role: 'user' | 'assistant' | 'system' | 'narration' | 'dialogue'
  content: string
  html?: boolean
}

interface Choice {
  id: string
  text: string
  type: 'action' | 'dialogue' | 'investigation' | 'movement' | 'internal'
}

const choiceTypeStyles = {
  action: 'border-primary-300 bg-primary-50 hover:bg-primary-100',
  dialogue: 'border-pink-300 bg-pink-50 hover:bg-pink-100',
  investigation: 'border-amber-300 bg-amber-50 hover:bg-amber-100',
  movement: 'border-green-300 bg-green-50 hover:bg-green-100',
  internal: 'border-purple-300 bg-purple-50 hover:bg-purple-100',
}

export default function Play() {
  const { storyId } = useParams<{ storyId: string }>()
  const navigate = useNavigate()
  const [messages, setMessages] = useState<Message[]>([])
  const [choices, setChoices] = useState<Choice[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [connected, setConnected] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  const { sendMessage, lastMessage, readyState } = useWebSocket(
    sessionId ? `ws://localhost:8000/api/stories/${storyId}/session/ws?session_id=${sessionId}` : null
  )

  useEffect(() => {
    if (lastMessage) {
      try {
        const data = JSON.parse(lastMessage)
        handleServerMessage(data)
      } catch (e) {
        console.error('Failed to parse message:', e)
      }
    }
  }, [lastMessage])

  useEffect(() => {
    setConnected(readyState === WebSocket.OPEN)
  }, [readyState])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, choices])

  const handleServerMessage = (data: any) => {
    switch (data.type) {
      case 'turn_start':
        setLoading(true)
        break
      case 'turn_chunk':
        // Append to last assistant message or create new
        setMessages((prev) => {
          const last = prev[prev.length - 1]
          if (last && last.role === 'assistant') {
            return [...prev.slice(0, -1), { ...last, content: last.content + data.content }]
          }
          return [...prev, { id: Date.now().toString(), role: 'assistant', content: data.content }]
        })
        break
      case 'turn_complete':
        setLoading(false)
        setChoices(data.llm_response.choices || [])
        // Replace streaming message with final
        setMessages((prev) => {
          const last = prev[prev.length - 1]
          if (last && last.role === 'assistant') {
            return [...prev.slice(0, -1), { 
              id: Date.now().toString(), 
              role: 'narration', 
              content: data.llm_response.narration,
              html: true
            }]
          }
          return [...prev, { 
            id: Date.now().toString(), 
            role: 'narration', 
            content: data.llm_response.narration,
            html: true
          }]
        })
        // Add dialogue
        data.llm_response.dialogue?.forEach((d: any) => {
          setMessages((prev) => [...prev, { 
            id: Date.now().toString() + Math.random(), 
            role: 'dialogue', 
            content: `<strong>${d.speaker}:</strong> ${d.text}`,
            html: true
          }])
        })
        break
      case 'image_generated':
        // Could show notification
        break
      case 'error':
        setLoading(false)
        alert(data.message)
        break
    }
  }

  const startSession = async () => {
    try {
      const res = await fetch(`http://localhost:8000/api/stories/${storyId}/session/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ story_id: storyId }),
      })
      const data = await res.json()
      setSessionId(data.session_id)
      // Add opening narration
      setMessages([
        { id: '1', role: 'narration', content: data.opening_narration, html: true },
      ])
      setChoices(data.choices || [])
    } catch (e) {
      console.error('Failed to start session:', e)
    }
  }

  const sendInput = () => {
    if (!input.trim() || loading) return
    const text = input.trim()
    setInput('')
    setLoading(true)
    setMessages((prev) => [...prev, { id: Date.now().toString(), role: 'user', content: `<strong>You:</strong> ${text}`, html: true }])
    setChoices([])
    
    if (sessionId && connected) {
      sendMessage(JSON.stringify({ type: 'turn', player_input: text }))
    } else {
      // Fallback to REST
      fetch(`http://localhost:8000/api/stories/${storyId}/session/turn`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ story_id: storyId, session_id: sessionId, player_input: text }),
      }).then(r => r.json()).then(handleTurnResponse)
    }
  }

  const handleTurnResponse = (data: any) => {
    setLoading(false)
    setMessages((prev) => [
      ...prev,
      { id: Date.now().toString(), role: 'narration', content: data.llm_response.narration, html: true },
    ])
    data.llm_response.dialogue?.forEach((d: any) => {
      setMessages((prev) => [...prev, { 
        id: Date.now().toString() + Math.random(), 
        role: 'dialogue', 
        content: `<strong>${d.speaker}:</strong> ${d.text}`,
        html: true
      }])
    })
    setChoices(data.llm_response.choices || [])
  }

  const selectChoice = (choiceId: string) => {
    const choice = choices.find(c => c.id === choiceId)
    if (choice) {
      setInput(`/choice ${choiceId}`)
      sendInput()
    }
  }

  const handleCommand = (command: string) => {
    setInput(command)
    sendInput()
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendInput()
    }
  }

  // Auto-start session
  useEffect(() => {
    if (storyId && !sessionId) {
      startSession()
    }
  }, [storyId])

  return (
    <div className="h-[calc(100vh-8rem)] flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-xl font-bold">Story: {storyId}</h1>
          <p className="text-sm text-surface-500">Interactive session</p>
        </div>
        <div className="flex items-center gap-2">
          <span className={clsx('w-2 h-2 rounded-full', connected ? 'bg-green-500' : 'bg-red-500')} />
          <Button variant="ghost" size="sm"><Settings className="w-4 h-4" /></Button>
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 overflow-hidden flex">
        {/* Main chat */}
        <div className="flex-1 flex flex-col min-w-0">
          <div className="flex-1 overflow-y-auto p-4 space-y-4" role="log" aria-live="polite">
            {messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            {loading && <TypingIndicator />}
            <div ref={messagesEndRef} />
          </div>

          {/* Choices */}
          {choices.length > 0 && (
            <div className="border-t border-surface-200 p-4 bg-surface-50">
              <h3 className="text-sm font-medium text-surface-700 mb-3">What do you do?</h3>
              <div className="grid gap-2 sm:grid-cols-2">
                {choices.map((choice) => (
                  <button
                    key={choice.id}
                    onClick={() => selectChoice(choice.id)}
                    className={clsx(
                      'choice-button',
                      choiceTypeStyles[choice.type] || choiceTypeStyles.action
                    )}
                  >
                    {choice.text}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Input */}
          <div className="border-t border-surface-200 p-4 bg-white">
            <div className="flex gap-2">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Type your action or /command..."
                className="flex-1 px-4 py-3 rounded-lg border border-surface-300 focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none min-h-[52px] max-h-40"
                disabled={loading}
                rows={1}
              />
              <Button onClick={sendInput} disabled={!input.trim() || loading} loading={loading} size="lg">
                <Send className="w-5 h-5" />
              </Button>
            </div>
            <div className="flex flex-wrap gap-2 mt-2 text-xs text-surface-500">
              <kbd className="px-2 py-0.5 bg-surface-100 rounded">/look</kbd>
              <kbd className="px-2 py-0.5 bg-surface-100 rounded">/inventory</kbd>
              <kbd className="px-2 py-0.5 bg-surface-100 rounded">/recall</kbd>
              <kbd className="px-2 py-0.5 bg-surface-100 rounded">/image</kbd>
              <kbd className="px-2 py-0.5 bg-surface-100 rounded">/retcon</kbd>
            </div>
          </div>
        </div>

        {/* Sidebar */}
        <aside className="w-72 border-l border-surface-200 bg-surface-50 flex flex-col hidden lg:flex">
          <div className="p-4 border-b border-surface-200">
            <h3 className="font-semibold mb-2">Quick Actions</h3>
            <div className="grid gap-2">
              <Button variant="ghost" className="justify-start" onClick={() => handleCommand('/look')}>
                <Image className="w-4 h-4 mr-2" /> Look Around
              </Button>
              <Button variant="ghost" className="justify-start" onClick={() => handleCommand('/inventory')}>
                🎒 Inventory
              </Button>
              <Button variant="ghost" className="justify-start" onClick={() => handleCommand('/recall')}>
                🔍 Recall Memory
              </Button>
              <Button variant="ghost" className="justify-start" onClick={() => handleCommand('/image')}>
                <Image className="w-4 h-4 mr-2" /> Generate Image
              </Button>
              <Button variant="ghost" className="justify-start" onClick={() => handleCommand('/retcon')}>
                <RotateCcw className="w-4 h-4 mr-2" /> Retcon
              </Button>
            </div>
          </div>
          <div className="flex-1 p-4 overflow-y-auto">
            <h3 className="font-semibold mb-2">Session Info</h3>
            <p className="text-sm text-surface-600">Session: {sessionId?.slice(0, 8) || 'Not started'}</p>
            <p className="text-sm text-surface-600 mt-1">Messages: {messages.length}</p>
            <p className="text-sm text-surface-600 mt-1">Choices: {choices.length}</p>
          </div>
        </aside>
      </div>
    </div>
  )
}

function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === 'user'
  const isSystem = message.role === 'system'

  return (
    <div className={clsx(
      'flex gap-3 animate-in',
      isUser && 'flex-row-reverse'
    )}>
      <div className={clsx(
        'w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 text-xs font-medium',
        isUser ? 'bg-primary-100 text-primary-700' :
        isSystem ? 'bg-amber-100 text-amber-700' :
        message.role === 'dialogue' ? 'bg-pink-100 text-pink-700' :
        'bg-purple-100 text-purple-700'
      )}>
        {isUser ? 'You' : isSystem ? 'Sys' : message.role === 'dialogue' ? '◆' : '¶'}
      </div>
      <div className={clsx(
        'max-w-[70%] rounded-2xl px-4 py-2',
        isUser ? 'bg-primary-500 text-white rounded-br-none' :
        isSystem ? 'bg-amber-50 text-amber-800 border border-amber-200' :
        message.role === 'dialogue' ? 'bg-pink-50 text-surface-800 border border-pink-200 rounded-bl-none' :
        'bg-purple-50 text-surface-800 border border-purple-200 rounded-bl-none'
      )}>
        <div 
          className="prose prose-sm max-w-none"
          dangerouslySetInnerHTML={{ __html: message.content }}
        />
      </div>
    </div>
  )
}

function TypingIndicator() {
  return (
    <div className="flex gap-3 animate-in">
      <div className="w-8 h-8 rounded-full bg-purple-100 flex items-center justify-center flex-shrink-0">
        <span className="text-purple-700 text-xs">⋯</span>
      </div>
      <div className="bg-purple-50 border border-purple-200 rounded-2xl px-4 py-2 rounded-bl-none">
        <div className="flex gap-1">
          <span className="w-2 h-2 bg-purple-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
          <span className="w-2 h-2 bg-purple-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
          <span className="w-2 h-2 bg-purple-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
        </div>
      </div>
    </div>
  )
}