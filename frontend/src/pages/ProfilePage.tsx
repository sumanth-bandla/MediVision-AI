// src/pages/ProfilePage.tsx
import { useState } from 'react'
import { useAuth } from '../hooks/useAuth'
import { supabase } from '../services/supabase'
import { motion } from 'framer-motion'
import { User, Mail, Shield, Save } from 'lucide-react'
import toast from 'react-hot-toast'

export default function ProfilePage() {
  const { user } = useAuth()
  const [name, setName] = useState(user?.full_name || '')
  const [saving, setSaving] = useState(false)

  const save = async () => {
    setSaving(true)
    const { error } = await supabase.from('profiles').upsert({ id: user!.id, full_name: name })
    if (error) toast.error(error.message)
    else toast.success('Profile updated')
    setSaving(false)
  }

  return (
    <div className="p-6 lg:p-8 space-y-6 max-w-2xl">
      <div>
        <h1 className="text-3xl font-bold text-slate-100 flex items-center gap-3">
          <User className="text-electric-400" size={28} /> Profile
        </h1>
      </div>

      <motion.div className="glass-card p-6 space-y-5" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
        <div className="flex items-center gap-4 pb-5 border-b border-white/5">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-electric-400/30 to-cyan-500/30 flex items-center justify-center text-2xl font-bold text-electric-300">
            {user?.email?.[0]?.toUpperCase()}
          </div>
          <div>
            <p className="text-lg font-semibold text-slate-100">{user?.full_name || 'User'}</p>
            <div className="flex items-center gap-2 mt-1">
              <span className={`badge ${user?.role === 'admin' ? 'badge-yellow' : 'badge-blue'}`}>
                {user?.role === 'admin' ? '🛡 Admin' : '👤 Researcher'}
              </span>
            </div>
          </div>
        </div>

        <div>
          <label className="text-sm font-medium text-slate-300 block mb-2">Full Name</label>
          <div className="relative">
            <User size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
            <input value={name} onChange={e => setName(e.target.value)}
              className="input-field pl-10" placeholder="Your name" />
          </div>
        </div>

        <div>
          <label className="text-sm font-medium text-slate-300 block mb-2">Email</label>
          <div className="relative">
            <Mail size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
            <input value={user?.email || ''} readOnly className="input-field pl-10 opacity-60 cursor-not-allowed" />
          </div>
          <p className="text-xs text-slate-500 mt-1">Email cannot be changed here. Contact support.</p>
        </div>

        <div>
          <label className="text-sm font-medium text-slate-300 block mb-2">Role</label>
          <div className="relative">
            <Shield size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
            <input value={user?.role || 'user'} readOnly className="input-field pl-10 opacity-60 cursor-not-allowed capitalize" />
          </div>
        </div>

        <button onClick={save} disabled={saving} className="btn-primary flex items-center gap-2 disabled:opacity-60">
          <Save size={16} /> {saving ? 'Saving…' : 'Save Changes'}
        </button>
      </motion.div>

      <motion.div className="glass-card p-6" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.1 }}>
        <h3 className="font-semibold text-slate-100 mb-4">Account Details</h3>
        <div className="space-y-3 text-sm">
          <div className="flex justify-between">
            <span className="text-slate-500">Member Since</span>
            <span className="text-slate-300">{user?.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Account Type</span>
            <span className="text-slate-300 capitalize">{user?.role}</span>
          </div>
        </div>
      </motion.div>
    </div>
  )
}
