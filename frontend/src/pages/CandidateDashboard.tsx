import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Briefcase, Calendar, FileText, Upload, XCircle } from 'lucide-react'
import { api } from '../services/api'
import { ScoreBadge, StatCard } from '../components/ui/StatCard'

export const CandidateDashboard: React.FC = () => {
  const [profile, setProfile] = useState<any>(null)
  const [apps, setApps] = useState<any[]>([])
  const [interviews, setInterviews] = useState<any[]>([])

  const load = async () => {
    const [p, a, i] = await Promise.all([
      api.get('/candidates/me'),
      api.get('/applications?include_withdrawn=true'),
      api.get('/interviews'),
    ])
    setProfile(p.data)
    setApps(a.data)
    setInterviews(i.data)
  }

  useEffect(() => {
    load()
  }, [])

  const withdraw = async (id: number) => {
    await api.post(`/applications/${id}/withdraw`)
    load()
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">My Career Dashboard</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Track your applications, resume parsing status, and upcoming interviews.
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/resumes/upload" className="btn-secondary"><Upload className="h-4 w-4" /> Upload Resume</Link>
          <Link to="/jobs" className="btn-primary"><Briefcase className="h-4 w-4" /> Browse Jobs</Link>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard label="Applications" value={apps.length} icon={Briefcase} accent="blue" />
        <StatCard label="Uploaded Resumes" value={profile?.resume_count ?? 0} icon={FileText} accent="violet" />
        <StatCard label="Upcoming Interviews" value={interviews.filter((i) => i.status === 'scheduled').length} icon={Calendar} accent="cyan" />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="glass-card p-6">
          <h2 className="mb-4 text-lg font-semibold">My Applications</h2>
          <div className="space-y-3">
            {apps.length === 0 && <p className="text-sm text-slate-500">No applications yet. Browse open roles to apply!</p>}
            {apps.map((a) => (
              <div key={a.id} className="flex items-center justify-between rounded-xl border border-slate-200 p-4 dark:border-white/10">
                <div>
                  <div className="font-semibold">{a.job_title}</div>
                  <div className="mt-1 flex items-center gap-2 text-xs text-slate-500">
                    <span className="rounded-full bg-blue-500/15 px-2 py-0.5 font-medium text-blue-500">
                      {a.is_withdrawn ? 'Withdrawn' : a.stage}
                    </span>
                    <ScoreBadge score={a.match_score} />
                  </div>
                </div>
                {!a.is_withdrawn && a.stage !== 'Selected' && a.stage !== 'Rejected' && (
                  <button onClick={() => withdraw(a.id)} className="flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs text-rose-400 hover:bg-rose-500/10">
                    <XCircle className="h-3.5 w-3.5" /> Withdraw
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card p-6">
          <h2 className="mb-4 text-lg font-semibold">Scheduled Interviews</h2>
          <div className="space-y-3">
            {interviews.length === 0 && <p className="text-sm text-slate-500">No interviews scheduled yet.</p>}
            {interviews.map((i) => (
              <div key={i.id} className="rounded-xl border border-slate-200 p-4 dark:border-white/10">
                <div className="flex items-center justify-between">
                  <div className="font-semibold">{i.title}</div>
                  <span className="rounded-full bg-cyan-500/15 px-2 py-0.5 text-[11px] font-medium capitalize text-cyan-400">{i.status}</span>
                </div>
                <div className="mt-1 text-xs text-slate-500">
                  {new Date(i.scheduled_at).toLocaleString()} • {i.duration_minutes} mins • {i.mode.toUpperCase()}
                </div>
                {i.meeting_link_or_location && (
                  <div className="mt-1.5 text-xs text-blue-400">{i.meeting_link_or_location}</div>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
