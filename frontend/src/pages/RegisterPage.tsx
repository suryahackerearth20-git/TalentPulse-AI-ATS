import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Sparkles, ArrowRight } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export const RegisterPage: React.FC = () => {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [role, setRole] = useState<'candidate' | 'recruiter'>('candidate')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [orgName, setOrgName] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const user = await register({
        full_name: fullName,
        email,
        password,
        role,
        organization_name: role === 'recruiter' ? orgName : undefined,
      })
      navigate(user.role === 'recruiter' ? '/dashboard' : '/candidate')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Registration failed.')
    } finally {
      setLoading(false)
    }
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
          <h1 className="text-2xl font-bold">Create your account</h1>
          <p className="mt-1 text-sm text-slate-400">Join as a job seeker or hiring team member.</p>

          <div className="mt-5 grid grid-cols-2 gap-2 rounded-xl bg-white/5 p-1">
            {(['candidate', 'recruiter'] as const).map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => setRole(r)}
                className={`rounded-lg py-2 text-xs font-semibold capitalize transition ${
                  role === r ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'
                }`}
              >
                {r}
              </button>
            ))}
          </div>

          {error && (
            <div className="mt-4 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Full Name</label>
              <input required value={fullName} onChange={(e) => setFullName(e.target.value)} className="glass-input" placeholder="Alex Rivera" />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Email</label>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="glass-input" placeholder="alex@example.com" />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Password</label>
              <input type="password" minLength={6} required value={password} onChange={(e) => setPassword(e.target.value)} className="glass-input" placeholder="Min. 6 characters" />
            </div>
            {role === 'recruiter' && (
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-300">Organization Name</label>
                <input required value={orgName} onChange={(e) => setOrgName(e.target.value)} className="glass-input" placeholder="Acme AI Corp" />
              </div>
            )}
            <button type="submit" disabled={loading} className="btn-primary w-full py-3">
              {loading ? 'Creating account...' : 'Create Account'} <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-400">
            Already registered?{' '}
            <Link to="/login" className="font-semibold text-cyan-400 hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}
