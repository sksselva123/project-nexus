import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { register } from '../api.js'

export default function Register() {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const navigate = useNavigate()

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await register(email, name, password)
      navigate('/dashboard')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  function fillDemo() {
    setName('Demo User')
    setEmail('demo@nexus.ai')
    setPassword('Demo1234')
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-navy-900 p-4">
      <div className="bg-navy-800 border border-navy-600 rounded-xl p-8 w-full max-w-md">
        <h1 className="text-2xl font-bold text-white">
          Project <span className="text-brand-light">Nexus</span>
        </h1>
        <p className="text-sm text-slate-400 mt-1">Create your account</p>
        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-sm text-slate-300 mb-1">Name</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full bg-navy-900 border border-navy-600 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-brand"
              placeholder="Your name"
            />
          </div>
          <div>
            <label className="block text-sm text-slate-300 mb-1">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full bg-navy-900 border border-navy-600 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-brand"
              placeholder="you@example.com"
            />
          </div>
          <div>
            <label className="block text-sm text-slate-300 mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-navy-900 border border-navy-600 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-brand"
              placeholder="••••••••"
            />
          </div>
          {error && <p className="text-sm text-red-400">{error}</p>}
          <button
            type="submit"
            disabled={busy}
            className="w-full bg-brand hover:bg-brand-dark disabled:opacity-50 text-white font-medium py-2.5 rounded-lg"
          >
            {busy ? 'Creating account…' : 'Register'}
          </button>
        </form>
        <button
          type="button"
          onClick={fillDemo}
          className="w-full mt-3 bg-navy-700 hover:bg-navy-600 text-slate-200 text-sm font-medium py-2.5 rounded-lg"
        >
          Fill demo login (demo@nexus.ai / Demo1234)
        </button>
        <p className="text-sm text-slate-400 mt-4 text-center">
          Already have an account?{' '}
          <Link to="/login" className="text-brand-light hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  )
}
