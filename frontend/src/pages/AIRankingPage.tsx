import React, { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { AlertCircle, CheckCircle2, RefreshCw, ShieldCheck, Sparkles } from 'lucide-react'
import { api } from '../services/api'
import { ScoreBadge } from '../components/ui/StatCard'

export const AIRankingPage: React.FC = () => {
  const [searchParams] = useSearchParams()
  const [jobs, setJobs] = useState<any[]>([])
  const [jobId, setJobId] = useState<string>(searchParams.get('jobId') || '')
  const [data, setData] = useState<any>(null)
  const [includePool, setIncludePool] = useState(true)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    api.get('/jobs').then((res) => {
      setJobs(res.data)
      if (!jobId && res.data.length > 0) {
        setJobId(String(res.data[0].id))
      }
    })
  }, [])

  const loadRankings = async (jid: string) => {
    if (!jid) return
    const res = await api.get(`/matching/job/${jid}`)
    setData(res.data)
  }

  useEffect(() => {
    if (jobId) loadRankings(jobId)
  }, [jobId])

  const runRanking = async () => {
    if (!jobId) return
    setLoading(true)
    try {
      const res = await api.post(`/matching/job/${jobId}/rank-all?include_talent_pool=${includePool}`)
      setData(res.data)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold">
            <Sparkles className="h-6 w-6 text-violet-400" /> AI Candidate Ranking
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Explainable NLP matching combining semantic similarity, skills, experience, education & projects.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <select className="glass-input w-72" value={jobId} onChange={(e) => setJobId(e.target.value)}>
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>{j.title}</option>
            ))}
          </select>
          <label className="flex items-center gap-1.5 text-xs text-slate-500">
            <input type="checkbox" checked={includePool} onChange={(e) => setIncludePool(e.target.checked)} />
            Include Talent Pool
          </label>
          <button onClick={runRanking} disabled={loading || !jobId} className="btn-primary">
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            {loading ? 'Ranking...' : 'Re-Run NLP Matcher'}
          </button>
        </div>
      </div>

      <div className="flex items-start gap-3 rounded-2xl border border-cyan-500/30 bg-cyan-500/10 p-4 text-xs text-cyan-200">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-cyan-400" />
        <div>
          <strong>Fairness & Human-in-the-Loop Guarantee:</strong> AI match scores are assistive decision-support signals only. Protected characteristics (gender, religion, ethnicity, age, disability, photographs) are strictly excluded from scoring.
        </div>
      </div>

      <div className="space-y-4">
        {data?.rankings?.length === 0 && (
          <div className="glass-card p-8 text-center text-sm text-slate-500">
            No candidates ranked yet for this role. Click <strong>Re-Run NLP Matcher</strong> to score applicants.
          </div>
        )}

        {data?.rankings?.map((r: any, idx: number) => (
          <div key={r.id} className="glass-card p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-violet-600 text-sm font-bold text-white">
                  #{idx + 1}
                </div>
                <div>
                  <Link to={`/candidates/${r.candidate_id}`} className="text-lg font-bold hover:text-cyan-400">
                    {r.candidate_name}
                  </Link>
                  <div className="text-xs text-slate-500">
                    {r.candidate_headline || r.candidate_email} • {r.candidate_experience_years}y exp •{' '}
                    <span className="text-blue-400">{r.stage}</span>
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <span className="rounded-lg bg-slate-200 px-2 py-0.5 text-[10px] font-mono text-slate-600 dark:bg-white/10 dark:text-slate-300">
                  {r.engine_used}
                </span>
                <ScoreBadge score={r.overall_score} />
              </div>
            </div>

            <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">{r.explanation}</p>

            {/* Sub-scores */}
            <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-5">
              {[
                ['Semantic', r.semantic_score, 'bg-cyan-500'],
                ['Skills', r.skill_score, 'bg-blue-500'],
                ['Experience', r.experience_score, 'bg-violet-500'],
                ['Education', r.education_score, 'bg-emerald-500'],
                ['Projects', r.project_score, 'bg-amber-500'],
              ].map(([label, val, color]) => (
                <div key={label as string} className="rounded-xl border border-slate-200 p-3 dark:border-white/10">
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-slate-500">{label}</span>
                    <span className="font-semibold">{val}%</span>
                  </div>
                  <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-200 dark:bg-white/10">
                    <div className={`h-full rounded-full ${color}`} style={{ width: `${Math.min(100, Number(val))}%` }} />
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
              <div>
                <div className="mb-1.5 flex items-center gap-1 text-xs font-semibold text-emerald-400">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Matched Skills ({r.matched_skills.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {r.matched_skills.map((s: string) => (
                    <span key={s} className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-xs text-emerald-400">{s}</span>
                  ))}
                </div>
              </div>
              <div>
                <div className="mb-1.5 flex items-center gap-1 text-xs font-semibold text-rose-400">
                  <AlertCircle className="h-3.5 w-3.5" /> Missing Required Skills ({r.missing_required_skills.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {r.missing_required_skills.length === 0 ? (
                    <span className="text-xs text-slate-500">None — all required skills matched!</span>
                  ) : (
                    r.missing_required_skills.map((s: string) => (
                      <span key={s} className="rounded-md bg-rose-500/15 px-2 py-0.5 text-xs text-rose-400">{s}</span>
                    ))
                  )}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
