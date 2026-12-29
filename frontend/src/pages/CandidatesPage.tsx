import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { MapPin, Search, User } from 'lucide-react'
import { api } from '../services/api'

export const CandidatesPage: React.FC = () => {
  const [candidates, setCandidates] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [skill, setSkill] = useState('')

  const load = async () => {
    const params: any = {}
    if (q.trim()) params.q = q.trim()
    if (skill.trim()) params.skill = skill.trim()
    const { data } = await api.get('/candidates', { params })
    setCandidates(data)
  }

  useEffect(() => {
    load()
  }, [])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Candidate Talent Pool</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Browse parsed candidate profiles, filter by technical skills, and inspect AI insights.
        </p>
      </div>

      <div className="glass-card flex flex-wrap gap-3 p-4">
        <div className="relative min-w-[200px] flex-1">
          <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
          <input className="glass-input pl-9" placeholder="Search name, email, or headline..." value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && load()} />
        </div>
        <input className="glass-input w-48" placeholder="Filter skill (e.g. Python)" value={skill} onChange={(e) => setSkill(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && load()} />
        <button onClick={load} className="btn-secondary">Filter</button>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {candidates.map((c) => (
          <Link key={c.id} to={`/candidates/${c.id}`} className="glass-card block p-5 transition hover:border-blue-500/40">
            <div className="flex items-start gap-3">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500/20 to-violet-500/20 text-cyan-400">
                <User className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <div className="truncate font-semibold">{c.full_name}</div>
                <div className="truncate text-xs text-slate-500">{c.headline || c.email}</div>
                <div className="mt-1 flex items-center gap-2 text-xs text-slate-500">
                  <MapPin className="h-3 w-3" /> {c.location || 'Unspecified'} • {c.total_experience_years}y exp
                </div>
              </div>
            </div>
            <div className="mt-4 flex flex-wrap gap-1.5">
              {c.skills.slice(0, 6).map((s: any) => (
                <span key={s.name} className="rounded-md bg-blue-500/10 px-2 py-0.5 text-[11px] font-medium text-blue-500 dark:text-cyan-300">
                  {s.name}
                </span>
              ))}
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}
