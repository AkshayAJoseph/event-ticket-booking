import { useAuth } from '../context/AuthContext'

interface NavbarProps {
  activeTab: 'events' | 'bookings'
  onTabChange: (tab: 'events' | 'bookings') => void
}

export function Navbar({ activeTab, onTabChange }: NavbarProps) {
  const { user, logout } = useAuth()

  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-20">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <div className="flex items-center gap-6">
          <span className="text-xl font-bold text-indigo-600 tracking-tight">TicketBook</span>
          <nav className="flex items-center gap-1">
            <button
              onClick={() => onTabChange('events')}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition ${
                activeTab === 'events'
                  ? 'bg-indigo-50 text-indigo-700'
                  : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              Events
            </button>
            <button
              onClick={() => onTabChange('bookings')}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition ${
                activeTab === 'bookings'
                  ? 'bg-indigo-50 text-indigo-700'
                  : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              My Bookings
            </button>
          </nav>
        </div>

        <div className="flex items-center gap-3">
          <div className="hidden sm:flex items-center gap-2 text-sm text-slate-600">
            <span>{user?.name}</span>
            {user?.role === 'admin' && (
              <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-amber-100 text-amber-800">
                Admin
              </span>
            )}
          </div>
          <button
            onClick={logout}
            className="px-3 py-1.5 text-sm font-medium text-slate-600 hover:text-slate-900 hover:bg-slate-100 rounded-lg transition"
          >
            Logout
          </button>
        </div>
      </div>
    </header>
  )
}