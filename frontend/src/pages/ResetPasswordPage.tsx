import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { AlertCircle, Brain, Lock } from 'lucide-react'
import toast from 'react-hot-toast'
import { supabase } from '../services/supabase'
import { getAuthErrorMessage } from '../services/authErrors'
import { useAuthRateLimitCooldown } from '../hooks/useAuthRateLimitCooldown'
import RateLimitNotice from '../components/ui/RateLimitNotice'

export default function ResetPasswordPage() {
  const navigate = useNavigate()
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const { remainingSeconds, startCooldown } = useAuthRateLimitCooldown()

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault()
    setError('')
    if (password.length < 8) {
      setError('Password must be at least 8 characters.')
      return
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setLoading(true)
    try {
      const { data: sessionData, error: sessionError } = await supabase.auth.getSession()
      if (sessionError) throw sessionError
      if (!sessionData.session) {
        throw new Error('This password reset link is invalid or expired. Request a new link.')
      }

      const { error: updateError } = await supabase.auth.updateUser({ password })
      if (updateError) throw updateError
      toast.success('Password updated.')
      navigate('/dashboard', { replace: true })
    } catch (err) {
      startCooldown(err)
      setError(getAuthErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-navy-950 flex items-center justify-center px-4">
      <motion.div className="w-full max-w-md" initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }}>
        <div className="glass-card p-8 shadow-glass">
          <div className="text-center mb-8">
            <div className="w-14 h-14 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-electric-400 to-cyan-500 flex items-center justify-center shadow-glow">
              <Brain size={28} className="text-white" />
            </div>
            <h1 className="text-2xl font-bold text-slate-100">Choose a new password</h1>
          </div>
          <form onSubmit={handleSubmit} className="space-y-5">
            <RateLimitNotice seconds={remainingSeconds} />
            {error && (
              <div role="alert" className="flex items-start gap-2 p-3 bg-red-500/10 border border-red-500/30 rounded-xl text-sm text-red-300">
                <AlertCircle size={16} className="mt-0.5 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}
            <label className="block">
              <span className="text-sm font-medium text-slate-300">New password</span>
              <span className="relative block mt-2">
                <Lock size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
                <input type="password" autoComplete="new-password" value={password}
                  onChange={(event) => setPassword(event.target.value)} className="input-field pl-10"
                  placeholder="8+ characters" required />
              </span>
            </label>
            <label className="block">
              <span className="text-sm font-medium text-slate-300">Confirm new password</span>
              <input type="password" autoComplete="new-password" value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)} className="input-field mt-2"
                placeholder="Repeat password" required />
            </label>
            <button type="submit" disabled={loading || remainingSeconds > 0} className="btn-primary w-full disabled:opacity-60">
              {loading ? 'Updating…' : remainingSeconds > 0 ? 'Wait before updating password' : 'Update Password'}
            </button>
          </form>
          <p className="text-center text-sm text-slate-400 mt-6">
            <Link to="/forgot-password" className="text-electric-400 hover:text-electric-300">Request a new reset link</Link>
          </p>
        </div>
      </motion.div>
    </div>
  )
}
