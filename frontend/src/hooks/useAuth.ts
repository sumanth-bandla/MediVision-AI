// src/hooks/useAuth.ts
import { useEffect } from 'react'
import type { User as SupabaseUser } from '@supabase/supabase-js'
import { supabase } from '../services/supabase'
import { useAuthStore } from '../store/authStore'
import type { User } from '../types'

export function useAuth() {
  const { user, loading, initialized, setUser, setLoading, setInitialized, signOut } = useAuthStore()

  useEffect(() => {
    if (initialized) return

    const setUserFromSession = async (sessionUser: SupabaseUser | null) => {
      try {
        if (!sessionUser) {
          setUser(null)
          return
        }

        let profile: { full_name: string | null; role: string | null; avatar_url: string | null } | null = null
        try {
          const result = await supabase
            .from('profiles')
            .select('full_name, role, avatar_url')
            .eq('id', sessionUser.id)
            .maybeSingle()
          if (result.error) console.warn('[MediVision] Could not load user profile:', result.error.message)
          profile = result.data
        } catch (error) {
          console.warn('[MediVision] Could not load user profile:', error)
        }

        setUser({
          id: sessionUser.id,
          email: sessionUser.email || '',
          full_name: profile?.full_name || sessionUser.user_metadata.full_name,
          role: profile?.role === 'admin' ? 'admin' : 'user',
          avatar_url: profile?.avatar_url || undefined,
          created_at: sessionUser.created_at,
        } satisfies User)
      } finally {
        setLoading(false)
      }
    }

    let active = true
    const initialize = async () => {
      setLoading(true)
      localStorage.removeItem('medivision-token')
      localStorage.removeItem('medivision-user')
      try {
        const { data, error } = await supabase.auth.getSession()
        if (error) throw error
        if (active) await setUserFromSession(data.session?.user || null)
      } catch (error) {
        console.error('[MediVision] Could not initialize authentication:', error)
        if (active) setUser(null)
      } finally {
        if (active) {
          setLoading(false)
          setInitialized(true)
        }
      }
    }

    void initialize()
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      if (active) {
        window.setTimeout(() => {
          if (active) void setUserFromSession(session?.user || null)
        }, 0)
      }
    })

    return () => {
      active = false
      subscription.unsubscribe()
    }
  }, [initialized, setUser, setLoading, setInitialized])

  return { user, loading, initialized, signOut }
}
