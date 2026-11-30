export function isAuthRateLimitError(error: unknown): boolean {
  if (!error || typeof error !== 'object') return false
  const details = error as { message?: unknown; code?: unknown; status?: unknown }
  const text = `${typeof details.message === 'string' ? details.message : ''} ${typeof details.code === 'string' ? details.code : ''}`.toLowerCase()
  return details.status === 429
    || text.includes('too many requests')
    || text.includes('too many attempts')
    || text.includes('rate limit')
    || text.includes('rate_limit')
    || text.includes('over_request_rate_limit')
    || text.includes('over_email_send_rate_limit')
}

export function getAuthErrorMessage(error: unknown): string {
  const message = error instanceof Error ? error.message : 'Authentication request failed'
  const normalized = message.toLowerCase()

  if (normalized.includes('email not confirmed')) {
    return 'Email not confirmed. Confirm your email, or disable Confirm email in Supabase for local development.'
  }
  if (normalized.includes('invalid login credentials')) {
    return 'Email or password is incorrect.'
  }
  if (normalized.includes('user already registered')) {
    return 'An account may already exist for this email. Try signing in or resetting the password.'
  }
  if (isAuthRateLimitError(error)) {
    return 'Supabase temporarily rate-limited authentication. Wait for the countdown before trying again.'
  }
  if (normalized.includes('failed to fetch') || normalized.includes('network')) {
    return 'Could not reach Supabase Auth. Check your connection and Supabase project settings.'
  }
  return message
}
