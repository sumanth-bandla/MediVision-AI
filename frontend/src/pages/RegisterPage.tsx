// src/pages/RegisterPage.tsx
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Brain, Mail, Lock, User, AlertCircle, CheckCircle } from 'lucide-react'
import toast from 'react-hot-toast'
import { supabase } from '../services/supabase'
import { useAuthStore } from '../store/authStore'
import { getAuthErrorMessage } from '../services/authErrors'
import { useAuthRateLimitCooldown } from '../hooks/useAuthRateLimitCooldown'
import RateLimitNotice from '../components/ui/RateLimitNotice'

export default function RegisterPage() {
  const navigate = useNavigate()
  const setUser = useAuthStore((state) => state.setUser)
  const { remainingSeconds, startCooldown } = useAuthRateLimitCooldown()
  const [form, setForm] = useState({ name: '', email: '', password: '', confirm: '' })
  const [loading, setLoading] = useState(false)
  const [resending, setResending] = useState(false)
  const [error, setError] = useState('')
  const [resendNotice, setResendNotice] = useState('')
  const [confirmationRequired, setConfirmationRequired] = useState(false)
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.value }))

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (form.password !== form.confirm) { setError('Passwords do not match.'); return }
    if (form.password.length < 8) { setError('Password must be at least 8 characters.'); return }
    setLoading(true)
    try {
      const { data, error: signupError } = await supabase.auth.signUp({
        email: form.email,
        password: form.password,
        options: {
          data: { full_name: form.name },
          emailRedirectTo: window.location.origin,
        },
      })
      if (signupError) throw signupError
      if (!data.user) throw new Error('Supabase did not return a user')
      if (data.user && !data.session) {
        setConfirmationRequired(true)
        return
      }
      setUser({
        id: data.user.id,
        email: data.user.email || form.email,
        full_name: data.user.user_metadata.full_name,
        role: 'user',
        created_at: data.user.created_at,
      })
      toast.success('Account created!')
      navigate('/dashboard')
    } catch (err) {
      startCooldown(err)
      setError(getAuthErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  const resendConfirmation = async () => {
    setError('')
    setResendNotice('')
    setResending(true)
    try {
      const { error: resendError } = await supabase.auth.resend({
        type: 'signup',
        email: form.email.trim(),
        options: { emailRedirectTo: window.location.origin },
      })
      if (resendError) throw resendError
      setResendNotice('Supabase accepted the request, but this does not confirm delivery. Check spam, and ask the project owner to configure SMTP if no email arrives.')
      toast.success('Confirmation request accepted by Supabase')
    } catch (err) {
      startCooldown(err)
      setError(getAuthErrorMessage(err))
    } finally {
      setResending(false)
    }
  }

  if (confirmationRequired) {
    return (
      <div className="min-h-screen bg-navy-950 flex items-center justify-center px-4">
        <motion.div className="glass-card p-8 max-w-md w-full text-center shadow-glass"
          initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }}>
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-emerald-400/20 flex items-center justify-center">
            <CheckCircle size={32} className="text-emerald-400" />
          </div>
          <h2 className="text-2xl font-bold text-slate-100 mb-2">Check your email</h2>
          <p className="text-slate-400 text-sm mb-6">
            Supabase requires email confirmation for this project. A link was requested for{' '}
            <strong className="text-slate-200">{form.email}</strong>, but the app cannot verify that it reached your inbox.
            Check spam. For local development, disable <strong>Confirm email</strong> in Supabase Authentication;
            for email delivery, configure SMTP in the Supabase project.
          </p>
          {error && (
            <div role="alert" className="flex items-start gap-2 p-3 mb-3 bg-red-500/10 border border-red-500/30 rounded-xl text-sm text-red-300 text-left">
              <AlertCircle size={16} className="mt-0.5 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}
          <RateLimitNotice seconds={remainingSeconds} />
          {resendNotice && (
            <p role="status" className="text-xs text-cyan-200/80 mb-3">{resendNotice}</p>
          )}
          <button
            type="button"
            onClick={resendConfirmation}
            disabled={resending || remainingSeconds > 0}
            className="btn-secondary w-full mb-3 disabled:opacity-60"
          >
            {resending ? 'Requesting confirmation email…' : 'Resend confirmation email'}
          </button>
          <Link to="/login" className="btn-primary w-full text-center block">Go to Sign In</Link>
        </motion.div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-navy-950 flex items-center justify-center px-4 relative overflow-hidden">
      <div className="absolute top-20 left-20 w-72 h-72 bg-electric-400/5 rounded-full blur-3xl" />

      <motion.div className="w-full max-w-md" initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }}>
        <div className="glass-card p-8 shadow-glass">
          <div className="text-center mb-8">
            <div className="w-14 h-14 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-electric-400 to-cyan-500 flex items-center justify-center shadow-glow">
              <Brain size={28} className="text-white" />
            </div>
            <h1 className="text-2xl font-bold text-slate-100">Create account</h1>
            <p className="text-slate-400 text-sm mt-1">Research access to MediVision AI</p>
          </div>

          <form onSubmit={handleRegister} className="space-y-4">
            <RateLimitNotice seconds={remainingSeconds} />
            {error && (
              <div className="flex items-center gap-2 p-3 bg-red-500/10 border border-red-500/30 rounded-xl text-sm text-red-300">
                <AlertCircle size={16} className="flex-shrink-0" /> {error}
              </div>
            )}

            {[
              { k: 'name' as const, label: 'Full Name', icon: User, type: 'text', placeholder: 'Dr. Jane Smith' },
              { k: 'email' as const, label: 'Email', icon: Mail, type: 'email', placeholder: 'you@example.com' },
              { k: 'password' as const, label: 'Password', icon: Lock, type: 'password', placeholder: '8+ characters' },
              { k: 'confirm' as const, label: 'Confirm Password', icon: Lock, type: 'password', placeholder: 'Repeat password' },
            ].map(({ k, label, icon: Icon, type, placeholder }) => (
              <div key={k}>
                <label className="text-sm font-medium text-slate-300 block mb-2">{label}</label>
                <div className="relative">
                  <Icon size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
                  <input type={type} value={form[k]} onChange={set(k)}
                    className="input-field pl-10" placeholder={placeholder} required />
                </div>
              </div>
            ))}

            <button type="submit" disabled={loading || remainingSeconds > 0} className="btn-primary w-full mt-2 disabled:opacity-60">
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full spinner" />
                  Creating account…
                </span>
              ) : remainingSeconds > 0 ? 'Wait before creating account' : 'Create Account'}
            </button>
          </form>

          <p className="text-center text-sm text-slate-400 mt-6">
            Already have an account?{' '}
            <Link to="/login" className="text-electric-400 hover:text-electric-300 font-medium transition-colors">Sign in</Link>
          </p>
        </div>
      </motion.div>
    </div>
  )
}
