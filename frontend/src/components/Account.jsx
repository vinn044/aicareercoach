import { useEffect, useState } from 'react'

const AUTH_URL = '/api/auth'

export default function Account() {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)
  const [mode, setMode] = useState('login')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    async function restoreSession() {
      try {
        const response = await fetch(`${AUTH_URL}/me/`, { signal: controller.signal })
        if (response.ok) {
          const data = await response.json()
          if (!controller.signal.aborted) setUser(data.user)
        } else if (response.status !== 401) {
          throw new Error('Unable to check your account session.')
        }
      } catch {
        if (!controller.signal.aborted) setError('Unable to check your account session. You can try signing in again.')
      } finally {
        if (!controller.signal.aborted) setReady(true)
      }
    }
    restoreSession()
    return () => controller.abort()
  }, [])

  async function submit(event) {
    event.preventDefault()
    if (pending) return
    const data = Object.fromEntries(new FormData(event.currentTarget))
    const action = user ? 'logout' : mode
    setPending(true)
    setError('')

    try {
      const csrf = await fetch(`${AUTH_URL}/csrf/`, { cache: 'no-store' })
      if (!csrf.ok) throw new Error('Unable to start a secure session. Please try again.')
      const { csrfToken } = await csrf.json()
      const response = await fetch(`${AUTH_URL}/${action}/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
        body: JSON.stringify(data),
      })
      const result = await response.json().catch(() => ({}))
      if (!response.ok) {
        const validation = Object.values(result.errors || {}).flat().map(({ message }) => message)
        throw new Error(validation.join(' ') || result.error || (response.status === 429
          ? 'Too many attempts. Please try again later.'
          : 'Unable to complete your request. Please try again.'))
      }
      setUser(result.user || null)
      setMode('login')
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setPending(false)
    }
  }

  const registering = mode === 'register'
  return (
    <section className="analyzer-section" id="account">
      <div className="section-heading"><h2>Account</h2></div>
      <form className="form-card" key={user ? 'signed-in' : mode} onSubmit={submit}>
        {!ready ? <p role="status">Checking your session…</p> : user ? (
          <>
            <p role="status">Signed in as <strong>{user.username}</strong></p>
            <div className="account-actions">
              <a className="apply-link" href="/resumes/">Saved resumes</a>
              <button type="submit" disabled={pending}>Sign out</button>
            </div>
          </>
        ) : (
          <>
            <div className="job-search">
              <label>Username
                <input name="username" autoComplete="username" maxLength={150} required />
              </label>
              {registering && <label>Email
                <input name="email" type="email" autoComplete="email" required />
              </label>}
              <label>Password
                <input name={registering ? 'password1' : 'password'} type="password"
                  autoComplete={registering ? 'new-password' : 'current-password'} required />
              </label>
              {registering && <label>Confirm password
                <input name="password2" type="password" autoComplete="new-password" required />
              </label>}
            </div>
            <div className="account-actions">
              <button type="submit" disabled={pending}>
                {pending ? 'Please wait…' : registering ? 'Create account' : 'Sign in'}
              </button>
              <button className="account-switch" type="button" disabled={pending} onClick={() => {
                setError('')
                setMode(registering ? 'login' : 'register')
              }}>
                {registering ? 'Already registered? Sign in' : 'Create an account'}
              </button>
            </div>
          </>
        )}
        {error && <p className="message error-message" role="alert">{error}</p>}
      </form>
    </section>
  )
}
