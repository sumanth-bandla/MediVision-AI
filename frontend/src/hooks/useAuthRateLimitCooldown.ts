import { useCallback, useEffect, useState } from 'react'
import { isAuthRateLimitError } from '../services/authErrors'

const COOLDOWN_SECONDS = 5 * 60

export function useAuthRateLimitCooldown() {
  const [cooldownUntil, setCooldownUntil] = useState(0)
  const [now, setNow] = useState(Date.now())

  useEffect(() => {
    if (cooldownUntil === 0) return

    const timer = window.setInterval(() => {
      const currentTime = Date.now()
      setNow(currentTime)
      if (currentTime >= cooldownUntil) setCooldownUntil(0)
    }, 1000)

    return () => window.clearInterval(timer)
  }, [cooldownUntil])

  const startCooldown = useCallback((error: unknown) => {
    if (!isAuthRateLimitError(error)) return false
    const deadline = Date.now() + COOLDOWN_SECONDS * 1000
    setNow(Date.now())
    setCooldownUntil(deadline)
    return true
  }, [])

  const remainingSeconds = Math.max(0, Math.ceil((cooldownUntil - now) / 1000))
  return { remainingSeconds, startCooldown }
}
