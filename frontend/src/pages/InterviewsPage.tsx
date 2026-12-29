import React, { useEffect, useState } from 'react'
import { Calendar, Plus, Star, X } from 'lucide-react'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'

export const InterviewsPage: React.FC = () => {
  const { user } = useAuth()
  const isStaff = user?.role === 'recruiter' || user?.role === 'super_admin'
  const [interviews, setInterviews] = useState<any[]>([])
  const [apps, setApps] = useState<any[]>([])
  const [showSchedule, setShowSchedule] = useState(false)
  const [fbTarget, setFbTarget] = useState<any>(null)

  const [form, setForm] = useState({
    application_id: '',
    title: '',
    interview_type: 'Technical',
    mode: 'online',
    scheduled_at: new Date(Date.now() + 86400000 * 2).toISOString().slice(0, 16),
    duration_minutes: 60,
    meeting_link_or_location: 'https://meet.google.com/new-interview',
    instructions: '',
    interviewer_name: 'Hiring Manager',
    interviewer_email: 'panel@novatech.ai',
  })

  const [fb, setFb] = useState({
    technical_score: 4,
    communication_score: 4,
    problem_solving_score: 4,
    culture_fit_score: 4,
    recommendation: 'hire',
    strengths: '',
    concerns: '',
    comments: '',
  })

  const load = async () => {
    const { data } = await api.get('/interviews')
    setInterviews(data)
    if (isStaff) {
      const a = await api.get('/applications')
      setApps(a.data)
      if (!form.application_id && a.data.length > 0) {
        setForm((prev) => ({ ...prev, application_id: String(a.data[0].id) }))
      }
    }
  }

  useEffect(() => {
    load()
  }, [])

  const schedule = async (e: React.FormEvent) => {
    e.preventDefault()
    await api.post('/interviews', {
      application_id: Number(form.application_id),
      title: form.title || 'Technical Interview Round',
      interview_type: form.interview_type,
      mode: form.mode,
      scheduled_at: new Date(form.scheduled_at).toISOString(),
      duration_minutes: Number(form.duration_minutes),
      meeting_link_or_location: form.meeting_link_or_location,
      instructions: form.instructions,
      interviewers: [{ name: form.interviewer_name, email: form.interviewer_email }],
    })
    setShowSchedule(false)
    load()
  }

  const submitFeedback = async (e: React.FormEvent) => {
    e.preventDefault()
    await api.post(`/interviews/${fbTarget.id}/feedback`, fb)
    setFbTarget(null)
    load()
  }

  const cancelInterview = async (id: number) => {
    await api.patch(`/interviews/${id}`, { status: 'cancelled' })
    load()
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold">
            <Calendar className="h-6 w-6 text-cyan-400" /> Interview Scheduling & Feedback
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Manage online/offline interview panels, status tracking, and structured scorecards.
          </p>
        </div>
        {isStaff && (
          <button onClick={() => setShowSchedule(true)} className="btn-primary">
            <Plus className="h-4 w-4" /> Schedule Interview
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {interviews.map((i) => (
          <div key={i.id} className="glass-card p-6">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h3 className="text-base font-bold">{i.title}</h3>
                <div className="text-xs text-slate-500">{i.candidate_name} • {i.job_title}</div>
              </div>
              <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                i.status === 'completed' ? 'bg-emerald-500/15 text-emerald-400' :
                i.status === 'cancelled' ? 'bg-rose-500/15 text-rose-400' :
                'bg-cyan-500/15 text-cyan-400'
              }`}>
                {i.status}
              </span>
            </div>

            <div className="mt-3 space-y-1 text-xs text-slate-500 dark:text-slate-400">
              <div><strong>When:</strong> {new Date(i.scheduled_at).toLocaleString()} ({i.duration_minutes} mins)</div>
              <div><strong>Type:</strong> {i.interview_type} • {i.mode.toUpperCase()}</div>
              {i.meeting_link_or_location && <div><strong>Location / Link:</strong> <span className="text-blue-400">{i.meeting_link_or_location}</span></div>}
              {i.instructions && <div><strong>Instructions:</strong> {i.instructions}</div>}
            </div>

            {i.feedback_entries?.length > 0 && (
              <div className="mt-4 space-y-2 border-t border-slate-200 pt-3 dark:border-white/10">
                {i.feedback_entries.map((f: any) => (
                  <div key={f.id} className="rounded-xl bg-emerald-500/10 p-3 text-xs">
                    <div className="flex items-center justify-between font-semibold text-emerald-400">
                      <span>{f.interviewer_name}</span>
                      <span className="flex items-center gap-1"><Star className="h-3.5 w-3.5 fill-current" /> {f.overall_rating}/5 ({f.recommendation.replace('_', ' ')})</span>
                    </div>
                    {f.strengths && <div className="mt-1 text-slate-300">Strengths: {f.strengths}</div>}
                  </div>
                ))}
              </div>
            )}

            {isStaff && i.status !== 'cancelled' && (
              <div className="mt-4 flex gap-2">
                <button onClick={() => setFbTarget(i)} className="btn-secondary text-xs">Submit Feedback</button>
                <button onClick={() => cancelInterview(i.id)} className="rounded-xl px-3 py-1.5 text-xs text-rose-400 hover:bg-rose-500/10">Cancel</button>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Schedule Modal */}
      {showSchedule && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <form onSubmit={schedule} className="glass-card relative w-full max-w-lg space-y-3 p-6">
            <button type="button" onClick={() => setShowSchedule(false)} className="absolute right-4 top-4"><X className="h-5 w-5" /></button>
            <h2 className="text-lg font-bold">Schedule New Interview</h2>
            <select required className="glass-input" value={form.application_id} onChange={(e) => setForm({ ...form, application_id: e.target.value })}>
              {apps.map((a) => <option key={a.id} value={a.id}>{a.candidate_name} — {a.job_title}</option>)}
            </select>
            <input required className="glass-input" placeholder="Interview Title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            <div className="grid grid-cols-2 gap-3">
              <select className="glass-input" value={form.interview_type} onChange={(e) => setForm({ ...form, interview_type: e.target.value })}>
                <option>Phone Screen</option><option>Technical</option><option>System Design</option><option>Behavioral</option><option>Final</option>
              </select>
              <select className="glass-input" value={form.mode} onChange={(e) => setForm({ ...form, mode: e.target.value })}>
                <option value="online">Online</option><option value="offline">Offline</option>
              </select>
            </div>
            <input type="datetime-local" required className="glass-input" value={form.scheduled_at} onChange={(e) => setForm({ ...form, scheduled_at: e.target.value })} />
            <input className="glass-input" placeholder="Meeting link or office address" value={form.meeting_link_or_location} onChange={(e) => setForm({ ...form, meeting_link_or_location: e.target.value })} />
            <div className="grid grid-cols-2 gap-3">
              <input className="glass-input" placeholder="Interviewer Name" value={form.interviewer_name} onChange={(e) => setForm({ ...form, interviewer_name: e.target.value })} />
              <input className="glass-input" placeholder="Interviewer Email" value={form.interviewer_email} onChange={(e) => setForm({ ...form, interviewer_email: e.target.value })} />
            </div>
            <textarea rows={2} className="glass-input" placeholder="Instructions for candidate..." value={form.instructions} onChange={(e) => setForm({ ...form, instructions: e.target.value })} />
            <button type="submit" className="btn-primary w-full">Schedule Interview</button>
          </form>
        </div>
      )}

      {/* Feedback Modal */}
      {fbTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <form onSubmit={submitFeedback} className="glass-card relative w-full max-w-lg space-y-3 p-6">
            <button type="button" onClick={() => setFbTarget(null)} className="absolute right-4 top-4"><X className="h-5 w-5" /></button>
            <h2 className="text-lg font-bold">Interview Feedback — {fbTarget.candidate_name}</h2>
            <div className="grid grid-cols-2 gap-3 text-xs">
              {(['technical_score', 'communication_score', 'problem_solving_score', 'culture_fit_score'] as const).map((k) => (
                <label key={k} className="block">
                  <span className="capitalize">{k.replace('_score', '').replace('_', ' ')} (1–5)</span>
                  <input type="number" min="1" max="5" step="0.5" className="glass-input mt-1" value={fb[k]} onChange={(e) => setFb({ ...fb, [k]: Number(e.target.value) })} />
                </label>
              ))}
            </div>
            <select className="glass-input" value={fb.recommendation} onChange={(e) => setFb({ ...fb, recommendation: e.target.value })}>
              <option value="strong_hire">Strong Hire</option>
              <option value="hire">Hire</option>
              <option value="hold">Hold</option>
              <option value="no_hire">No Hire</option>
            </select>
            <textarea rows={2} className="glass-input" placeholder="Key strengths..." value={fb.strengths} onChange={(e) => setFb({ ...fb, strengths: e.target.value })} />
            <textarea rows={2} className="glass-input" placeholder="Concerns (if any)..." value={fb.concerns} onChange={(e) => setFb({ ...fb, concerns: e.target.value })} />
            <button type="submit" className="btn-primary w-full">Save Feedback</button>
          </form>
        </div>
      )}
    </div>
  )
}
