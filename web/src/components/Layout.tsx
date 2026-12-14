import { Outlet, NavLink, useLocation } from 'react-router-dom'
import { useAppStore } from '../store/appStore'
import { Menu, X, ChevronLeft, BookOpen, Image, Settings, Plus, Sparkles } from 'lucide-react'
import { clsx } from 'clsx'

export default function Layout() {
  const { sidebarOpen, toggleSidebar } = useAppStore()
  const location = useLocation()

  const navItems = [
    { path: '/', label: 'Stories', icon: BookOpen },
    { path: '/wizard', label: 'New Story', icon: Plus },
    { path: '/settings', label: 'Settings', icon: Settings },
  ]

  return (
    <div className="min-h-screen flex">
      {/* Mobile sidebar overlay */}
      <div
        className={clsx(
          'fixed inset-0 z-40 bg-black/50 lg:hidden transition-opacity',
          sidebarOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'
        )}
        onClick={toggleSidebar}
        aria-hidden="true"
      />

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed lg:relative z-50 w-64 bg-white border-r border-surface-200 flex flex-col transition-transform duration-300 ease-in-out',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
        aria-label="Main navigation"
      >
        <div className="flex h-16 items-center justify-between px-4 border-b border-surface-200">
          <h1 className="text-xl font-bold text-primary-600">StoryWriter</h1>
          <button
            className="lg:hidden p-2 rounded-lg hover:bg-surface-100"
            onClick={toggleSidebar}
            aria-label="Close sidebar"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const isActive = location.pathname === item.path || 
              (item.path !== '/' && location.pathname.startsWith(item.path))
            return (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) => clsx(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-surface-600 hover:bg-surface-100 hover:text-surface-900'
                )}
              >
                <item.icon className="w-5 h-5 flex-shrink-0" aria-hidden="true" />
                {item.label}
              </NavLink>
            )
          })}
        </nav>

        <div className="p-3 border-t border-surface-200">
          <button className="w-full btn-secondary justify-center gap-2">
            <Sparkles className="w-4 h-4" />
            Create Story
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className={clsx('flex-1 min-w-0 lg:ml-0', sidebarOpen && 'lg:ml-64')}>
        {/* Mobile header */}
        <header className="lg:hidden h-16 bg-white border-b border-surface-200 flex items-center justify-between px-4">
          <button
            className="p-2 rounded-lg hover:bg-surface-100"
            onClick={toggleSidebar}
            aria-label="Open menu"
          >
            <Menu className="w-6 h-6" />
          </button>
          <h1 className="text-lg font-semibold">StoryWriter</h1>
          <div className="w-10" />
        </header>

        <div className="p-4 lg:p-6">
          <Outlet />
        </div>
      </main>
    </div>
  )
}