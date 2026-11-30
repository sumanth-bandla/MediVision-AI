// src/pages/ForgotPasswordPage.tsx
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Brain, Mail, ArrowLeft, CheckCircle } from 'lucide-react'
import { supabase } from '../services/supabase'
import { getAuthErrorMessage } from '../services/authErrors'
import { useAuthRateLimitCooldown } from '../hooks/useAuthRateLimitCooldown'
import RateLimitNotice from '../components/ui/RateLimitNotice'

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [loading, setLoading] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')
  const { remainingSeconds, startCooldown } = useAuthRateLimitCooldown()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const { error: resetError } = await supabase.auth.resetPasswordForEmail(email, {
        redirectTo: `${window.location.origin}/reset-password`,
      })
      if (resetError) throw resetError
      setSent(true)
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
          {!sent ? (
            <>
              <div className="text-center mb-8">
                <div className="w-14 h-14 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-electric-400 to-cyan-500 flex items-center justify-center shadow-glow">
                  <Brain size={28} className="text-white" />
                </div>
                <h1 className="text-2xl font-bold text-slate-100">Reset password</h1>
                <p className="text-slate-400 text-sm mt-1">Enter your email and we'll send a reset link</p>
              </div>
              <form onSubmit={handleSubmit} className="space-y-5">
                <RateLimitNotice seconds={remainingSeconds} />
                {error && <p role="alert" className="text-sm text-red-300">{error}</p>}
                <div>
                  <label className="text-sm font-medium text-slate-300 block mb-2">Email</label>
                  <div className="relative">
                    <Mail size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
                    <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                      className="input-field pl-10" placeholder="you@example.com" required />
                  </div>
                </div>
                <button type="submit" disabled={loading || remainingSeconds > 0} className="btn-primary w-full disabled:opacity-60">
                  {loading ? 'Sending…' : remainingSeconds > 0 ? 'Wait before requesting another link' : 'Send Reset Link'}
                </button>
              </form>
            </>
          ) : (
            <div className="text-center">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-emerald-400/20 flex items-center justify-center">
                <CheckCircle size={32} className="text-emerald-400" />
              </div>
              <h2 className="text-xl font-bold text-slate-100 mb-2">Email sent!</h2>
              <p className="text-slate-400 text-sm mb-6">Check your inbox for the password reset link.</p>
            </div>
          )}
          <div className="mt-6 text-center">
            <Link to="/login" className="text-sm text-slate-400 hover:text-slate-300 inline-flex items-center gap-1 transition-colors">
              <ArrowLeft size={14} /> Back to sign in
            </Link>
          </div>
        </div>
      </motion.div>
    </div>
  )
}
