import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Sparkles, ArrowRight, ShieldCheck, Briefcase, User } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export const LoginPage: React.FC = () => {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('recruiter@novatech.ai')
  const [password, setPassword] = useState('Recruiter@123')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const user = await login(email, password)
      if (user.role === 'super_admin') navigate('/admin')
      else if (user.role === 'recruiter') navigate('/dashboard')
      else navigate('/candidate')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Login failed. Please check credentials.')
    } finally {
      setLoading(false)
    }
  }

  const fillDemo = (e: string, p: string) => {
    setEmail(e)
    setPassword(p)
    setError('')
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#050814] px-4 py-10 text-slate-100">
      <div className="w-full max-w-md">
        <Link to="/" className="mb-8 flex items-center justify-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 via-violet-500 to-cyan-400">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <span className="text-xl font-bold">TalentPulse AI ATS</span>
        </Link>

        <div className="rounded-2xl border border-white/10 bg-[#0c1326]/90 p-8 shadow-2xl backdrop-blur-xl">
          <h1 className="text-2xl font-bold">Welcome back</h1>
          <p className="mt-1 text-sm text-slate-400">Sign in to access your recruitment workspace.</p>

          {error && (
            <div className="mt-4 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Email Address</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="glass-input"
                placeholder="you@company.com"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="glass-input"
                placeholder="••••••••"
              />
            </div>
            <button type="submit" disabled={loading} className="btn-primary w-full py-3">
              {loading ? 'Signing in...' : 'Sign In'} <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <div className="mt-6 border-t border-white/10 pt-5">
            <div className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
              Quick Demo Accounts
            </div>
            <div className="grid grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => fillDemo('admin@talentpulse.ai', 'Admin@123')}
                className="flex flex-col items-center gap-1 rounded-xl border border-white/10 bg-white/5 p-2.5 text-[11px] hover:border-violet-500/50 hover:bg-violet-500/10"
              >
                <ShieldCheck className="h-4 w-4 text-violet-400" /> Admin
              </button>
              <button
                type="button"
                onClick={() => fillDemo('recruiter@novatech.ai', 'Recruiter@123')}
                className="flex flex-col items-center gap-1 rounded-xl border border-white/10 bg-white/5 p-2.5 text-[11px] hover:border-blue-500/50 hover:bg-blue-500/10"
              >
                <Briefcase className="h-4 w-4 text-blue-400" /> Recruiter
              </button>
              <button
                type="button"
                onClick={() => fillDemo('candidate@example.com', 'Candidate@123')}
                className="flex flex-col items-center gap-1 rounded-xl border border-white/10 bg-white/5 p-2.5 text-[11px] hover:border-cyan-500/50 hover:bg-cyan-500/10"
              >
                <User className="h-4 w-4 text-cyan-400" /> Candidate
              </button>
            </div>
          </div>

          <p className="mt-6 text-center text-sm text-slate-400">
            Don't have an account?{' '}
            <Link to="/register" className="font-semibold text-cyan-400 hover:underline">
              Create account
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}
