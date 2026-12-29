import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Briefcase, MapPin, Plus, Search, Sparkles, Trash2 } from 'lucide-react'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'

export const JobsPage: React.FC = () => {
  const { user } = useAuth()
  const [jobs, setJobs] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [employmentType, setEmploymentType] = useState('')
  const isStaff = user?.role === 'recruiter' || user?.role === 'super_admin'

  const load = async () => {
    const params: any = {}
    if (q.trim()) params.q = q.trim()
    if (employmentType) params.employment_type = employmentType
    const { data } = await api.get('/jobs', { params })
    setJobs(data)
  }

  useEffect(() => {
    load()
  }, [employmentType])

  const handleDelete = async (id: number) => {
    if (!confirm('Delete this job posting?')) return
    await api.delete(`/jobs/${id}`)
    load()
  }

  const togglePublish = async (job: any) => {
    await api.patch(`/jobs/${job.id}`, {
      is_published: !job.is_published,
      status: !job.is_published ? 'active' : 'closed',
    })
    load()
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">{isStaff ? 'Job Management' : 'Open Job Vacancies'}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Search, filter, and manage active recruitment positions.
          </p>
        </div>
        {isStaff && (
          <Link to="/jobs/new" className="btn-primary">
            <Plus className="h-4 w-4" /> Create Job
          </Link>
        )}
      </div>

      <div className="glass-card flex flex-wrap items-center gap-3 p-4">
        <div className="relative min-w-[220px] flex-1">
          <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
          <input
            className="glass-input pl-9"
            placeholder="Search jobs by title, department, or keyword..."
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && load()}
          />
        </div>
        <select className="glass-input w-44" value={employmentType} onChange={(e) => setEmploymentType(e.target.value)}>
          <option value="">All Types</option>
          <option value="Full-time">Full-time</option>
          <option value="Part-time">Part-time</option>
          <option value="Contract">Contract</option>
          <option value="Internship">Internship</option>
          <option value="Remote">Remote</option>
        </select>
        <button onClick={load} className="btn-secondary">Search</button>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {jobs.map((job) => (
          <div key={job.id} className="glass-card flex flex-col justify-between p-6">
            <div>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <Link to={`/jobs/${job.id}`} className="text-lg font-semibold hover:text-cyan-400">
                    {job.title}
                  </Link>
                  <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
                    <span className="flex items-center gap-1"><Briefcase className="h-3.5 w-3.5" /> {job.department}</span>
                    <span className="flex items-center gap-1"><MapPin className="h-3.5 w-3.5" /> {job.location}</span>
                    <span>{job.employment_type}</span>
                    {job.salary_range && <span className="text-emerald-500">{job.salary_range}</span>}
                  </div>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                    job.is_published && job.status === 'active'
                      ? 'bg-emerald-500/15 text-emerald-500'
                      : 'bg-slate-500/20 text-slate-400'
                  }`}
                >
                  {job.is_published ? job.status : 'draft'}
                </span>
              </div>

              <p className="mt-3 line-clamp-2 text-sm text-slate-600 dark:text-slate-400">{job.description}</p>

              <div className="mt-4 flex flex-wrap gap-1.5">
                {job.required_skills.slice(0, 6).map((sk: string) => (
                  <span key={sk} className="rounded-lg bg-blue-500/10 px-2 py-0.5 text-xs font-medium text-blue-600 dark:text-cyan-300">
                    {sk}
                  </span>
                ))}
              </div>
            </div>

            <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-4 dark:border-white/10">
              <span className="text-xs text-slate-500">{job.applicant_count} applicant(s) • Min {job.min_experience_years}y exp</span>
              <div className="flex items-center gap-2">
                <Link to={`/jobs/${job.id}`} className="btn-secondary px-3 py-1.5 text-xs">View</Link>
                {isStaff && (
                  <>
                    <Link to={`/ranking?jobId=${job.id}`} className="inline-flex items-center gap-1 rounded-xl bg-violet-500/15 px-3 py-1.5 text-xs font-medium text-violet-400 hover:bg-violet-500/25">
                      <Sparkles className="h-3.5 w-3.5" /> Rank
                    </Link>
                    <button onClick={() => togglePublish(job)} className="rounded-xl bg-slate-200 px-3 py-1.5 text-xs font-medium dark:bg-white/10">
                      {job.is_published ? 'Close' : 'Publish'}
                    </button>
                    <button onClick={() => handleDelete(job.id)} className="rounded-xl p-1.5 text-rose-400 hover:bg-rose-500/10">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
