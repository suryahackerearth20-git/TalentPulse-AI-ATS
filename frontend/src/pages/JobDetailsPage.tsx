import React, { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, Briefcase, CheckCircle2, MapPin, Sparkles } from 'lucide-react'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'

export const JobDetailsPage: React.FC = () => {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const [job, setJob] = useState<any>(null)
  const [coverLetter, setCoverLetter] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    api.get(`/jobs/${id}`).then((res) => setJob(res.data)).catch(() => setError('Job not found'))
  }, [id])

  const handleApply = async () => {
    setError('')
    setMessage('')
    if (!user) {
      navigate('/login')
      return
    }
    try {
      await api.post('/applications', { job_id: Number(id), cover_letter: coverLetter })
      setMessage('Application submitted! Our AI matcher has calculated your profile match score.')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not submit application.')
    }
  }

  if (!job) return <div className="p-8 text-sm text-slate-400">{error || 'Loading job details...'}</div>

  const isStaff = user?.role === 'recruiter' || user?.role === 'super_admin'

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Link to="/jobs" className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-cyan-400">
        <ArrowLeft className="h-4 w-4" /> Back to Jobs
      </Link>

      <div className="glass-card p-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold">{job.title}</h1>
            <div className="mt-2 flex flex-wrap items-center gap-4 text-sm text-slate-500 dark:text-slate-400">
              <span className="flex items-center gap-1"><Briefcase className="h-4 w-4" /> {job.department}</span>
              <span className="flex items-center gap-1"><MapPin className="h-4 w-4" /> {job.location}</span>
              <span>{job.employment_type}</span>
              {job.salary_range && <span className="font-semibold text-emerald-500">{job.salary_range}</span>}
            </div>
          </div>
          {isStaff && (
            <Link to={`/ranking?jobId=${job.id}`} className="btn-primary">
              <Sparkles className="h-4 w-4" /> AI Candidate Ranking
            </Link>
          )}
        </div>

        <div className="mt-6 space-y-5">
          <div>
            <h2 className="text-base font-semibold">About the Role</h2>
            <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-600 dark:text-slate-300">{job.description}</p>
          </div>
          {job.responsibilities && (
            <div>
              <h2 className="text-base font-semibold">Key Responsibilities</h2>
              <p className="mt-2 whitespace-pre-line text-sm text-slate-600 dark:text-slate-300">{job.responsibilities}</p>
            </div>
          )}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="rounded-xl border border-slate-200 p-4 dark:border-white/10">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Required Skills</h3>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {job.required_skills.map((sk: string) => (
                  <span key={sk} className="rounded-lg bg-blue-500/15 px-2.5 py-1 text-xs font-medium text-blue-500 dark:text-cyan-300">{sk}</span>
                ))}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 p-4 dark:border-white/10">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">Preferred Skills</h3>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {job.preferred_skills.map((sk: string) => (
                  <span key={sk} className="rounded-lg bg-violet-500/15 px-2.5 py-1 text-xs font-medium text-violet-400">{sk}</span>
                ))}
              </div>
            </div>
          </div>
          <div className="text-xs text-slate-500">
            Minimum Experience: <strong>{job.min_experience_years} yrs</strong> • Education: <strong>{job.education_requirement || 'Flexible'}</strong>
          </div>
        </div>

        {!isStaff && (
          <div className="mt-8 border-t border-slate-200 pt-6 dark:border-white/10">
            <h2 className="text-base font-semibold">Apply for this position</h2>
            {message && (
              <div className="mt-3 flex items-center gap-2 rounded-xl bg-emerald-500/15 p-3 text-sm text-emerald-400">
                <CheckCircle2 className="h-4 w-4" /> {message}
              </div>
            )}
            {error && <div className="mt-3 rounded-xl bg-rose-500/15 p-3 text-sm text-rose-400">{error}</div>}
            <textarea
              rows={3}
              className="glass-input mt-3"
              placeholder="Optional cover letter or note to the hiring team..."
              value={coverLetter}
              onChange={(e) => setCoverLetter(e.target.value)}
            />
            <button onClick={handleApply} className="btn-primary mt-3">Submit Application</button>
          </div>
        )}
      </div>
    </div>
  )
}
