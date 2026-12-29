import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, Brain, Mail, MapPin, Phone, Sparkles } from 'lucide-react'
import { api } from '../services/api'
import { ScoreBadge } from '../components/ui/StatCard'

export const CandidateProfilePage: React.FC = () => {
  const { id } = useParams()
  const [cand, setCand] = useState<any>(null)
  const [summary, setSummary] = useState<any>(null)
  const [questions, setQuestions] = useState<any>(null)
  const [jobs, setJobs] = useState<any[]>([])
  const [selectedJobId, setSelectedJobId] = useState<number | ''>('')

  useEffect(() => {
    api.get(`/candidates/${id}`).then((res) => setCand(res.data))
    api.get('/jobs').then((res) => {
      setJobs(res.data)
      if (res.data.length > 0) setSelectedJobId(res.data[0].id)
    })
  }, [id])

  const loadSummary = async () => {
    const { data } = await api.get(`/assistant/candidate/${id}/summary`)
    setSummary(data)
  }

  const loadQuestions = async () => {
    if (!selectedJobId) return
    const { data } = await api.get(`/assistant/job/${selectedJobId}/candidate/${id}/questions`)
    setQuestions(data)
  }

  if (!cand) return <div className="p-8 text-sm text-slate-400">Loading candidate profile...</div>

  return (
    <div className="space-y-6">
      <Link to="/candidates" className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-cyan-400">
        <ArrowLeft className="h-4 w-4" /> Back to Candidates
      </Link>

      <div className="glass-card p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold">{cand.full_name}</h1>
            <p className="text-sm text-cyan-400">{cand.headline}</p>
            <div className="mt-2 flex flex-wrap gap-4 text-xs text-slate-500">
              <span className="flex items-center gap-1"><Mail className="h-3.5 w-3.5" /> {cand.email}</span>
              {cand.phone && <span className="flex items-center gap-1"><Phone className="h-3.5 w-3.5" /> {cand.phone}</span>}
              {cand.location && <span className="flex items-center gap-1"><MapPin className="h-3.5 w-3.5" /> {cand.location}</span>}
              <span>{cand.total_experience_years} yrs experience</span>
            </div>
          </div>
          <button onClick={loadSummary} className="btn-primary text-xs">
            <Sparkles className="h-3.5 w-3.5" /> Generate AI Summary
          </button>
        </div>

        <div className="mt-5 flex flex-wrap gap-1.5">
          {cand.skills.map((s: any) => (
            <span key={s.name} className="rounded-lg bg-blue-500/15 px-2.5 py-1 text-xs font-medium text-blue-500 dark:text-cyan-300">{s.name}</span>
          ))}
        </div>
      </div>

      {summary && (
        <div className="glass-card border-violet-500/30 p-6">
          <h2 className="flex items-center gap-2 text-base font-semibold text-violet-400">
            <Brain className="h-4 w-4" /> AI Executive Summary
          </h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{summary.executive_summary}</p>
          <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-slate-500 dark:text-slate-400">
            {summary.highlights.map((h: string, i: number) => <li key={i}>{h}</li>)}
          </ul>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="glass-card p-6">
          <h2 className="mb-3 text-base font-semibold">Applications</h2>
          <div className="space-y-2">
            {cand.applications.map((a: any) => (
              <div key={a.id} className="flex items-center justify-between rounded-xl border border-slate-200 p-3 dark:border-white/10">
                <div>
                  <div className="text-sm font-medium">{a.job_title}</div>
                  <div className="text-xs text-slate-500">{a.stage}</div>
                </div>
                <ScoreBadge score={a.match_score} />
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card p-6">
          <h2 className="mb-3 flex items-center gap-2 text-base font-semibold">
            <Sparkles className="h-4 w-4 text-cyan-400" /> AI Interview Question Generator
          </h2>
          <div className="flex gap-2">
            <select className="glass-input" value={selectedJobId} onChange={(e) => setSelectedJobId(Number(e.target.value))}>
              {jobs.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
            </select>
            <button onClick={loadQuestions} className="btn-secondary shrink-0 text-xs">Generate</button>
          </div>
          {questions && (
            <div className="mt-4 space-y-3 text-xs">
              <div>
                <div className="font-semibold text-cyan-400">Technical Deep-Dive</div>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-500 dark:text-slate-300">
                  {questions.technical_questions.map((q: string, i: number) => <li key={i}>{q}</li>)}
                </ul>
              </div>
              {questions.skill_gap_questions.length > 0 && (
                <div>
                  <div className="font-semibold text-amber-400">Skill Gap Probes</div>
                  <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-500 dark:text-slate-300">
                    {questions.skill_gap_questions.map((q: string, i: number) => <li key={i}>{q}</li>)}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
