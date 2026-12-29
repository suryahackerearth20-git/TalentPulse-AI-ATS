import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Kanban, MessageSquare, X } from 'lucide-react'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { ScoreBadge } from '../components/ui/StatCard'

const STAGES = [
  'Applied',
  'Resume Screening',
  'Shortlisted',
  'Assessment',
  'Interview Scheduled',
  'Interview Completed',
  'Selected',
  'Rejected',
]

export const PipelinePage: React.FC = () => {
  const { user } = useAuth()
  const [apps, setApps] = useState<any[]>([])
  const [jobs, setJobs] = useState<any[]>([])
  const [jobFilter, setJobFilter] = useState<string>('')
  const [dragId, setDragId] = useState<number | null>(null)
  const [activeApp, setActiveApp] = useState<any>(null)
  const [noteText, setNoteText] = useState('')
  const [rejectReason, setRejectReason] = useState('')

  const load = async () => {
    const params: any = {}
    if (jobFilter) params.job_id = Number(jobFilter)
    const [aRes, jRes] = await Promise.all([
      api.get('/applications', { params }),
      api.get('/jobs'),
    ])
    setApps(aRes.data)
    setJobs(jRes.data)
  }

  useEffect(() => {
    load()
  }, [jobFilter])

  // Real-time WebSocket pipeline updates
  useEffect(() => {
    if (!user?.organization_id) return
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl =
      import.meta.env.VITE_WS_URL
        ? `${import.meta.env.VITE_WS_URL}/${user.organization_id}`
        : `${proto}//localhost:8000/api/v1/ws/${user.organization_id}`
    let ws: WebSocket | null = null
    try {
      ws = new WebSocket(wsUrl)
      ws.onmessage = () => load()
    } catch {
      // silent fallback
    }
    return () => {
      ws?.close()
    }
  }, [user?.organization_id, jobFilter])

  const moveStage = async (appId: number, stage: string, rejection_reason?: string) => {
    await api.patch(`/applications/${appId}/stage`, { stage, rejection_reason })
    load()
  }

  const handleDrop = (stage: string) => {
    if (dragId === null) return
    if (stage === 'Rejected') {
      const target = apps.find((a) => a.id === dragId)
      if (target) setActiveApp({ ...target, pendingStage: 'Rejected' })
    } else {
      moveStage(dragId, stage)
    }
    setDragId(null)
  }

  const addNote = async () => {
    if (!activeApp || !noteText.trim()) return
    await api.post(`/applications/${activeApp.id}/notes`, { content: noteText })
    setNoteText('')
    const { data } = await api.get('/applications', { params: jobFilter ? { job_id: Number(jobFilter) } : {} })
    setApps(data)
    setActiveApp(data.find((x: any) => x.id === activeApp.id) || null)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold">
            <Kanban className="h-6 w-6 text-cyan-400" /> Hiring Pipeline
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Drag and drop candidate cards across stages with real-time WebSocket updates.
          </p>
        </div>
        <select className="glass-input w-72" value={jobFilter} onChange={(e) => setJobFilter(e.target.value)}>
          <option value="">All Job Vacancies</option>
          {jobs.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
        </select>
      </div>

      <div className="flex gap-4 overflow-x-auto pb-4">
        {STAGES.map((stage) => {
          const colApps = apps.filter((a) => a.stage === stage)
          return (
            <div
              key={stage}
              onDragOver={(e) => e.preventDefault()}
              onDrop={() => handleDrop(stage)}
              className="flex min-w-[270px] flex-1 flex-col rounded-2xl border border-slate-200 bg-slate-100/70 p-3 dark:border-white/10 dark:bg-[#090f20]"
            >
              <div className="mb-3 flex items-center justify-between px-1">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                  {stage}
                </span>
                <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[11px] font-bold dark:bg-white/10">
                  {colApps.length}
                </span>
              </div>
              <div className="flex-1 space-y-2.5">
                {colApps.map((a) => (
                  <div
                    key={a.id}
                    draggable
                    onDragStart={() => setDragId(a.id)}
                    onClick={() => {
                      setActiveApp(a)
                      setRejectReason(a.rejection_reason || '')
                    }}
                    className="cursor-grab rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm transition hover:border-blue-500/50 active:cursor-grabbing dark:border-white/10 dark:bg-[#101830]"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="text-sm font-semibold">{a.candidate_name}</div>
                      <ScoreBadge score={a.match_score} />
                    </div>
                    <div className="mt-1 truncate text-xs text-slate-500">{a.job_title}</div>
                    <div className="mt-2 flex flex-wrap gap-1">
                      {(a.candidate_skills || []).slice(0, 3).map((sk: string) => (
                        <span key={sk} className="rounded bg-blue-500/10 px-1.5 py-0.5 text-[10px] text-blue-400">{sk}</span>
                      ))}
                    </div>
                    <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400">
                      <span>{a.candidate_experience_years}y exp</span>
                      <span className="flex items-center gap-1"><MessageSquare className="h-3 w-3" /> {a.notes?.length || 0}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )
        })}
      </div>

      {/* Candidate Stage / Notes Modal */}
      {activeApp && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="glass-card relative max-h-[85vh] w-full max-w-lg overflow-y-auto p-6">
            <button onClick={() => setActiveApp(null)} className="absolute right-4 top-4 rounded-lg p-1 hover:bg-white/10">
              <X className="h-5 w-5" />
            </button>
            <h2 className="text-xl font-bold">{activeApp.candidate_name}</h2>
            <p className="text-xs text-slate-400">{activeApp.job_title} • <Link to={`/candidates/${activeApp.candidate_id}`} className="text-cyan-400 hover:underline">Full Profile</Link></p>

            <div className="mt-4">
              <label className="mb-1 block text-xs font-medium">Move to Stage</label>
              <select
                className="glass-input"
                value={activeApp.pendingStage || activeApp.stage}
                onChange={(e) => {
                  const s = e.target.value
                  setActiveApp({ ...activeApp, pendingStage: s })
                  if (s !== 'Rejected') moveStage(activeApp.id, s)
                }}
              >
                {STAGES.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>

            {(activeApp.pendingStage === 'Rejected' || activeApp.stage === 'Rejected') && (
              <div className="mt-3">
                <label className="mb-1 block text-xs font-medium text-rose-400">Rejection Reason</label>
                <textarea rows={2} className="glass-input" value={rejectReason} onChange={(e) => setRejectReason(e.target.value)} placeholder="Record objective reason..." />
                <button
                  onClick={async () => {
                    await moveStage(activeApp.id, 'Rejected', rejectReason)
                    setActiveApp(null)
                  }}
                  className="mt-2 rounded-xl bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white"
                >
                  Confirm Rejection
                </button>
              </div>
            )}

            <div className="mt-5 border-t border-white/10 pt-4">
              <div className="mb-2 text-xs font-semibold uppercase text-slate-400">Recruiter Notes</div>
              <div className="flex gap-2">
                <input className="glass-input" value={noteText} onChange={(e) => setNoteText(e.target.value)} placeholder="Add internal evaluation note..." />
                <button onClick={addNote} className="btn-primary shrink-0 px-3 text-xs">Add</button>
              </div>
              <div className="mt-3 space-y-2">
                {(activeApp.notes || []).map((n: any) => (
                  <div key={n.id} className="rounded-xl bg-white/5 p-3 text-xs">
                    <div className="font-semibold text-cyan-400">{n.author_name}</div>
                    <div className="mt-0.5 text-slate-300">{n.content}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
