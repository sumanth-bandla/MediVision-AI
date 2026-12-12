// src/components/layout/DashboardLayout.tsx
import { useEffect, useState } from 'react'
import { Outlet, NavLink, Link, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  LayoutDashboard, Brain, History, FlaskConical,
  User, LogOut, Menu, X, Shield, ChevronRight, Bell, Sun, Moon,
  PanelLeftClose, PanelLeftOpen, ScanLine, Eye, FileText, Settings, HelpCircle
} from 'lucide-react'
import { useAuth } from '../../hooks/useAuth'
import toast from 'react-hot-toast'
import { getAuthErrorMessage } from '../../services/authErrors'

const NAV = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Overview', end: true },
  { to: '/dashboard/analyze', icon: ScanLine, label: 'New Image Analysis' },
  { to: '/dashboard/history', icon: History, label: 'My Analysis History' },
  { to: '/dashboard/explanation', icon: Eye, label: 'AI Explanation' },
  { to: '/dashboard/models', icon: FlaskConical, label: 'Research Performance' },
  { to: '/dashboard/reports', icon: FileText, label: 'My Reports' },
  { to: '/dashboard/profile', icon: User, label: 'Profile' },
  { to: '/dashboard/settings', icon: Settings, label: 'Settings' },
  { to: '/dashboard/help', icon: HelpCircle, label: 'Help & Support' },
]

export default function DashboardLayout() {
  const { user, signOut } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [theme, setTheme] = useState<'dark' | 'light'>(() =>
    (localStorage.getItem('medivision-theme') as 'dark' | 'light') || 'dark'
  )

  useEffect(() => {
    document.documentElement.classList.toggle('light', theme === 'light')
  }, [theme])

  const toggleTheme = () => {
    const nextTheme = theme === 'dark' ? 'light' : 'dark'
    setTheme(nextTheme)
    document.documentElement.classList.toggle('light', nextTheme === 'light')
    localStorage.setItem('medivision-theme', nextTheme)
  }

  const handleSignOut = async () => {
    try {
      await signOut()
      toast.success('Signed out successfully')
      navigate('/')
    } catch (error) {
      toast.error(getAuthErrorMessage(error))
    }
  }

  const SidebarContent = () => (
    <div className="flex flex-col h-full">
      {/* Logo */}
      <div className={`py-5 border-b border-white/5 ${sidebarCollapsed ? 'px-3' : 'px-6'}`}>
        <Link to="/" aria-label="MediVision AI home" className="flex items-center gap-3 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-electric-400">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-electric-400 to-cyan-500 flex items-center justify-center shadow-glow flex-shrink-0">
            <Brain size={18} className="text-white" />
          </div>
          {!sidebarCollapsed && <div className="min-w-0">
            <h1 className="font-bold text-slate-100 text-sm leading-none">MediVision AI</h1>
            <p className="text-xs text-slate-500 mt-0.5">Research Platform</p>
          </div>}
        </Link>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {NAV.map(({ to, icon: Icon, label, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              `sidebar-link ${isActive ? 'active' : ''} ${sidebarCollapsed ? 'justify-center px-2' : ''}`
            }
            onClick={() => setSidebarOpen(false)}
            title={sidebarCollapsed ? label : undefined}
          >
            <Icon size={18} />
            {!sidebarCollapsed && <span>{label}</span>}
            {!sidebarCollapsed && <ChevronRight size={14} className="ml-auto opacity-0 group-hover:opacity-50 transition-opacity" />}
          </NavLink>
        ))}
        {user?.role === 'admin' && (
          <NavLink
            to="/admin"
            className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''} ${sidebarCollapsed ? 'justify-center px-2' : ''}`}
            onClick={() => setSidebarOpen(false)}
            title={sidebarCollapsed ? 'Admin' : undefined}
          >
            <Shield size={18} />
            {!sidebarCollapsed && <span>Admin</span>}
          </NavLink>
        )}
      </nav>

      {/* User */}
      <div className={`py-4 border-t border-white/5 ${sidebarCollapsed ? 'px-2' : 'px-3'}`}>
        {!sidebarCollapsed && <div className="glass-card p-3 mb-2">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-electric-400/30 to-cyan-500/30 flex items-center justify-center text-xs font-bold text-electric-300">
              {user?.email?.[0]?.toUpperCase() || 'U'}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-slate-200 truncate">
                {user?.full_name || 'User'}
              </p>
              <p className="text-xs text-slate-500 truncate">{user?.email}</p>
            </div>
          </div>
        </div>}
        <button
          onClick={handleSignOut}
          className={`sidebar-link w-full text-red-400 hover:text-red-300 hover:bg-red-500/10 ${sidebarCollapsed ? 'justify-center px-2' : ''}`}
          title={sidebarCollapsed ? 'Sign Out' : undefined}
        >
          <LogOut size={16} />
          {!sidebarCollapsed && <span>Sign Out</span>}
        </button>
      </div>
    </div>
  )

  return (
    <div className="flex h-screen overflow-hidden bg-navy-950">
      {/* Desktop sidebar */}
      <aside className={`hidden lg:flex flex-col border-r border-white/5 bg-navy-900/50 backdrop-blur-sm flex-shrink-0 transition-[width] duration-300 ${sidebarCollapsed ? 'w-20' : 'w-64'}`}>
        <SidebarContent />
      </aside>

      {/* Mobile sidebar */}
      <AnimatePresence>
        {sidebarOpen && (
          <>
            <motion.div
              className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 lg:hidden"
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              onClick={() => setSidebarOpen(false)}
            />
            <motion.aside
              className="fixed left-0 top-0 h-full w-72 bg-navy-900 border-r border-white/10 z-50 lg:hidden flex flex-col"
              initial={{ x: -300 }} animate={{ x: 0 }} exit={{ x: -300 }}
              transition={{ type: 'spring', damping: 25, stiffness: 300 }}
            >
              <div className="flex justify-end p-4">
                <button onClick={() => setSidebarOpen(false)} className="p-2 hover:bg-white/10 rounded-lg transition-colors">
                  <X size={20} />
                </button>
              </div>
              <SidebarContent />
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Main content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top bar */}
        <header className="h-16 flex items-center justify-between px-6 border-b border-white/5 bg-navy-900/30 backdrop-blur-sm flex-shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <button
              className="lg:hidden p-2 hover:bg-white/10 rounded-lg transition-colors"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu size={20} />
            </button>
            <Link to="/" aria-label="MediVision AI home" className="flex items-center gap-2.5 min-w-0 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-electric-400">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-electric-400 to-cyan-500 flex items-center justify-center shadow-glow flex-shrink-0">
                <Brain size={18} className="text-white" />
              </div>
              <div className="min-w-0">
                <span className="block font-bold text-slate-100 text-sm leading-tight">MediVision AI</span>
                <span className="hidden sm:block text-xs text-slate-500">Research Platform</span>
              </div>
            </Link>
            <div className="hidden lg:flex items-center">
              <button
                onClick={() => setSidebarCollapsed((value) => !value)}
                className="p-2 hover:bg-white/10 rounded-lg transition-colors text-slate-400"
                title={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              >
                {sidebarCollapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
              </button>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="badge badge-yellow hidden sm:flex">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 mr-1.5 animate-pulse" />
              Research Use Only
            </div>
            <button
              onClick={toggleTheme}
              className="p-2 hover:bg-white/10 rounded-lg transition-colors"
              title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
            >
              {theme === 'dark' ? <Sun size={18} className="text-slate-400" /> : <Moon size={18} className="text-slate-400" />}
            </button>
            <button className="p-2 hover:bg-white/10 rounded-lg transition-colors relative" title="Notifications">
              <Bell size={18} className="text-slate-400" />
            </button>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
