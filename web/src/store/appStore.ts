import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface Story {
  id: string
  title: string
  genre: string
  updatedAt: string
}

interface UIState {
  sidebarOpen: boolean
  theme: 'light' | 'dark' | 'system'
  setSidebarOpen: (open: boolean) => void
  toggleSidebar: () => void
  setTheme: (theme: 'light' | 'dark' | 'system') => void
}

interface StoryState {
  stories: Story[]
  currentStoryId: string | null
  setStories: (stories: Story[]) => void
  addStory: (story: Story) => void
  removeStory: (id: string) => void
  setCurrentStory: (id: string | null) => void
}

type AppState = UIState & StoryState

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      // UI State
      sidebarOpen: true,
      theme: 'system',
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
      setTheme: (theme) => set({ theme }),

      // Story State
      stories: [],
      currentStoryId: null,
      setStories: (stories) => set({ stories }),
      addStory: (story) => set((state) => ({ stories: [story, ...state.stories] })),
      removeStory: (id) => set((state) => ({ stories: state.stories.filter((s) => s.id !== id) })),
      setCurrentStory: (id) => set({ currentStoryId: id }),
    }),
    {
      name: 'storywriter-app',
      partialize: (state) => ({
        theme: state.theme,
        sidebarOpen: state.sidebarOpen,
        stories: state.stories,
        currentStoryId: state.currentStoryId,
      }),
    }
  )
)