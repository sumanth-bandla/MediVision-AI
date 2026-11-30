import { useEffect, useState } from 'react'
import { Settings, Sun, Moon, Bell, ShieldCheck } from 'lucide-react'
import toast from 'react-hot-toast'

export default function SettingsPage() {
  const [theme, setTheme] = useState<'dark' | 'light'>(
    (localStorage.getItem('medivision-theme') as 'dark' | 'light') || 'dark'
  )
  const [notifications, setNotifications] = useState(
    localStorage.getItem('medivision-notifications') !== 'off'
  )

  useEffect(() => {
    document.documentElement.classList.toggle('light', theme === 'light')
  }, [theme])

  const save = () => {
    localStorage.setItem('medivision-theme', theme)
    localStorage.setItem('medivision-notifications', notifications ? 'on' : 'off')
    document.documentElement.classList.toggle('light', theme === 'light')
    toast.success('Preferences saved')
  }

  return (
    <div className="p-6 lg:p-8 max-w-3xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-slate-100 flex items-center gap-3">
          <Settings className="text-electric-400" size={28} /> Settings
        </h1>
        <p className="text-slate-400 mt-1">Personalize your workspace</p>
      </div>

      <div className="glass-card p-6 space-y-6">
        <div>
          <h2 className="font-semibold text-slate-100 mb-3">Appearance</h2>
          <div className="grid grid-cols-2 gap-3">
            <button onClick={() => setTheme('dark')} className={`p-4 rounded-xl border text-left ${theme === 'dark' ? 'border-electric-400/40 bg-electric-400/10' : 'border-white/10'}`}>
              <Moon size={18} className="text-electric-300 mb-2" />
              <p className="text-sm font-medium text-slate-200">Dark</p>
            </button>
            <button onClick={() => setTheme('light')} className={`p-4 rounded-xl border text-left ${theme === 'light' ? 'border-electric-400/40 bg-electric-400/10' : 'border-white/10'}`}>
              <Sun size={18} className="text-amber-400 mb-2" />
              <p className="text-sm font-medium text-slate-200">Light</p>
            </button>
          </div>
        </div>

        <div className="flex items-center justify-between border-t border-white/5 pt-5">
          <div className="flex items-center gap-3">
            <Bell size={18} className="text-slate-400" />
            <div>
              <p className="text-sm font-medium text-slate-200">Success notifications</p>
              <p className="text-xs text-slate-500">Show confirmations for completed actions</p>
            </div>
          </div>
          <button
            onClick={() => setNotifications((value) => !value)}
            className={`relative h-6 w-11 rounded-full transition-colors ${notifications ? 'bg-electric-400' : 'bg-slate-700'}`}
            aria-label="Toggle success notifications"
          >
            <span className={`absolute top-1 h-4 w-4 rounded-full bg-white transition-all ${notifications ? 'left-6' : 'left-1'}`} />
          </button>
        </div>

        <div className="flex items-start gap-3 border-t border-white/5 pt-5">
          <ShieldCheck size={18} className="text-emerald-400 mt-0.5" />
          <div>
            <p className="text-sm font-medium text-slate-200">Privacy and account security</p>
            <p className="text-xs text-slate-500 mt-1">Analysis records remain private to your authenticated account.</p>
          </div>
        </div>

        <button onClick={save} className="btn-primary">Save Preferences</button>
      </div>
    </div>
  )
}
