// src/pages/LoginPage.tsx
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Brain, Mail, Lock, Eye, EyeOff, AlertCircle } from 'lucide-react'
import toast from 'react-hot-toast'
import { supabase } from '../services/supabase'
import { useAuthStore } from '../store/authStore'
import { getAuthErrorMessage } from '../services/authErrors'
import { useAuthRateLimitCooldown } from '../hooks/useAuthRateLimitCooldown'
import RateLimitNotice from '../components/ui/RateLimitNotice'

export default function LoginPage() {
  const navigate = useNavigate()
  const setUser = useAuthStore((state) => state.setUser)
  const { remainingSeconds, startCooldown } = useAuthRateLimitCooldown()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPass, setShowPass] = useState(false)
  const [loading, setLoading] = useState(false)
  const [resending, setResending] = useState(false)
  const [error, setError] = useState('')
  const emailNotConfirmed = /email[_ ]not[_ ]confirmed/i.test(error)

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const { data, error: loginError } = await supabase.auth.signInWithPassword({ email, password })
      if (loginError) throw loginError
      if (!data.user) throw new Error('Supabase did not return a user')
      setUser({
        id: data.user.id,
        email: data.user.email || email,
        full_name: data.user.user_metadata.full_name,
        role: 'user',
        created_at: data.user.created_at,
      })
      toast.success('Welcome back!')
      navigate('/dashboard')
    } catch (err) {
      startCooldown(err)
      setError(getAuthErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  const resendConfirmation = async () => {
    if (!email.trim()) {
      setError('Enter your email address first.')
      return
    }

    setResending(true)
    try {
      const { error: resendError } = await supabase.auth.resend({
        type: 'signup',
        email: email.trim(),
        options: { emailRedirectTo: window.location.origin },
      })
      if (resendError) throw resendError
      toast.success('Supabase accepted the confirmation request. Check spam; delivery depends on SMTP.')
    } catch (err) {
      startCooldown(err)
      setError(getAuthErrorMessage(err))
    } finally {
      setResending(false)
    }
  }

  return (
    <div className="min-h-screen bg-navy-950 flex items-center justify-center px-4 relative overflow-hidden">
      <div className="absolute top-20 right-20 w-72 h-72 bg-electric-400/5 rounded-full blur-3xl" />
      <div className="absolute bottom-20 left-20 w-56 h-56 bg-cyan-500/5 rounded-full blur-3xl" />

      <motion.div
        className="w-full max-w-md"
        initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}
      >
        <div className="glass-card p-8 shadow-glass">
          <div className="text-center mb-8">
            <div className="w-14 h-14 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-electric-400 to-cyan-500 flex items-center justify-center shadow-glow">
              <Brain size={28} className="text-white" />
            </div>
            <h1 className="text-2xl font-bold text-slate-100">Welcome back</h1>
            <p className="text-slate-400 text-sm mt-1">Sign in to MediVision AI</p>
          </div>

          <form onSubmit={handleLogin} className="space-y-5">
            <RateLimitNotice seconds={remainingSeconds} />
            {error && (
              <div className="flex items-center gap-2 p-3 bg-red-500/10 border border-red-500/30 rounded-xl text-sm text-red-300">
                <AlertCircle size={16} className="flex-shrink-0" />
                {error}
              </div>
            )}
            {emailNotConfirmed && (
              <div className="space-y-2">
                <button
                  type="button"
                  onClick={resendConfirmation}
                  disabled={resending || !email.trim() || remainingSeconds > 0}
                  className="btn-secondary w-full disabled:opacity-60"
                >
                  {resending ? 'Requesting confirmation email…' : 'Resend confirmation email'}
                </button>
                <p className="text-xs text-slate-500">
                  Check spam too. If no email arrives, the project owner must configure SMTP in Supabase Authentication settings.
                </p>
              </div>
            )}

            <div>
              <label className="text-sm font-medium text-slate-300 block mb-2">Email</label>
              <div className="relative">
                <Mail size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
                <input
                  type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                  className="input-field pl-10" placeholder="you@example.com" required
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between mb-2">
                <label className="text-sm font-medium text-slate-300">Password</label>
                <Link to="/forgot-password" className="text-sm text-electric-400 hover:text-electric-300 transition-colors">
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <Lock size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
                <input
                  type={showPass ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)}
                  className="input-field pl-10 pr-10" placeholder="••••••••" required
                />
                <button type="button" onClick={() => setShowPass(!showPass)}
                  className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300">
                  {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            <button type="submit" disabled={loading || remainingSeconds > 0} className="btn-primary w-full disabled:opacity-60 disabled:cursor-not-allowed">
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full spinner" />
                  Signing in…
                </span>
              ) : remainingSeconds > 0 ? 'Wait before signing in' : 'Sign In'}
            </button>
          </form>

          <p className="text-center text-sm text-slate-400 mt-6">
            Don't have an account?{' '}
            <Link to="/register" className="text-electric-400 hover:text-electric-300 font-medium transition-colors">
              Create one
            </Link>
          </p>
        </div>
      </motion.div>
    </div>
  )
}
