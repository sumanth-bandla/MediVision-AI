import { describe, expect, it } from 'vitest'
import { getAuthErrorMessage, isAuthRateLimitError } from './authErrors'

describe('authentication rate-limit errors', () => {
  it('recognizes Supabase HTTP 429 responses', () => {
    expect(isAuthRateLimitError({ status: 429, message: 'Too many requests' })).toBe(true)
  })

  it('recognizes Supabase rate-limit error codes', () => {
    expect(isAuthRateLimitError({ code: 'over_email_send_rate_limit' })).toBe(true)
  })

  it('does not classify ordinary credential errors as rate limits', () => {
    expect(isAuthRateLimitError(new Error('Invalid login credentials'))).toBe(false)
  })

  it('returns a clear message for rate-limited requests', () => {
    expect(getAuthErrorMessage({ status: 429, message: 'Too many requests' }))
      .toContain('rate-limited authentication')
  })
})
