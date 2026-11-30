interface RateLimitNoticeProps {
  seconds: number
}

export default function RateLimitNotice({ seconds }: RateLimitNoticeProps) {
  if (seconds <= 0) return null

  const minutes = Math.floor(seconds / 60).toString().padStart(2, '0')
  const remaining = (seconds % 60).toString().padStart(2, '0')

  return (
    <div role="status" aria-live="polite" className="rounded-xl border border-amber-400/30 bg-amber-500/10 p-3 text-sm text-amber-200">
      <p className="font-medium">Please wait {minutes}:{remaining} before retrying.</p>
      <p className="mt-1 text-xs text-amber-100/70">
        This is a 5-minute local cooldown suggestion. Supabase may continue rate-limiting after it ends.
      </p>
    </div>
  )
}
