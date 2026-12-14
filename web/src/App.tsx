import { Routes, Route, Navigate } from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from './services/queryClient'
import { AppProvider } from './store/appStore'
import { Toaster } from './components/ui/Toaster'
import Layout from './components/Layout'
import Home from './routes/Home'
import Wizard from './routes/Wizard'
import Play from './routes/Play'
import Gallery from './routes/Gallery'
import World from './routes/World'
import Settings from './routes/Settings'

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AppProvider>
        <div className="min-h-screen bg-surface-50">
          <Routes>
            <Route path="/" element={<Layout />}>
              <Route index element={<Home />} />
              <Route path="wizard" element={<Wizard />} />
              <Route path="play/:storyId" element={<Play />} />
              <Route path="gallery/:storyId" element={<Gallery />} />
              <Route path="world/:storyId" element={<World />} />
              <Route path="settings" element={<Settings />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          <Toaster />
        </div>
      </AppProvider>
    </QueryClientProvider>
  )
}

export default App