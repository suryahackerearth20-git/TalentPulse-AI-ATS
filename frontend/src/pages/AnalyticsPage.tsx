import React, { useEffect, useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
  AreaChart, Area,
} from 'recharts'
import { BarChart3, Clock, Target, TrendingUp, Users } from 'lucide-react'
import { api } from '../services/api'
import { StatCard } from '../components/ui/StatCard'

export const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<any>(null)

  useEffect(() => {
    api.get('/analytics/dashboard').then((res) => setData(res.data))
  }, [])

  if (!data) return <div className="p-8 text-sm text-slate-400">Loading analytics...</div>
  const k = data.kpis

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold">
          <BarChart3 className="h-6 w-6 text-violet-400" /> Recruitment Analytics
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Pipeline conversion rates, skill supply distribution, time-to-hire, and job-level velocity.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Avg Time to Hire" value={`${k.avg_time_to_hire_days}d`} icon={Clock} accent="cyan" />
        <StatCard label="Conversion Rate" value={`${k.conversion_rate_percent}%`} sublabel={`${k.selected_candidates} selected`} icon={Target} accent="emerald" />
        <StatCard label="Interview Success" value={`${k.interview_success_rate_percent}%`} icon={TrendingUp} accent="violet" />
        <StatCard label="Rejected Apps" value={k.rejected_applications} sublabel={`${k.total_applicants} total`} icon={Users} accent="rose" />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="glass-card p-6">
          <h2 className="mb-4 text-base font-semibold">Hiring Funnel by Stage</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.funnel}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                <XAxis dataKey="stage" tick={{ fontSize: 10, fill: '#94a3b8' }} interval={0} angle={-22} textAnchor="end" height={60} />
                <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 12 }} />
                <Bar dataKey="count" fill="#8b5cf6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card p-6">
          <h2 className="mb-4 text-base font-semibold">Candidate Skill Distribution</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.skill_distribution} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#94a3b8' }} allowDecimals={false} />
                <YAxis type="category" dataKey="skill" width={110} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 12 }} />
                <Bar dataKey="count" fill="#06b6d4" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="glass-card p-6">
        <h2 className="mb-4 text-base font-semibold">Job-Wise Applicant & Match Statistics</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500 dark:border-white/10">
                <th className="py-2.5">Job Title</th>
                <th className="py-2.5">Department</th>
                <th className="py-2.5">Applicants</th>
                <th className="py-2.5">Shortlisted</th>
                <th className="py-2.5">Selected</th>
                <th className="py-2.5">Avg AI Match</th>
              </tr>
            </thead>
            <tbody>
              {data.job_stats.map((js: any) => (
                <tr key={js.job_id} className="border-b border-slate-100 dark:border-white/5">
                  <td className="py-3 font-medium">{js.title}</td>
                  <td className="py-3 text-xs text-slate-500">{js.department}</td>
                  <td className="py-3">{js.applicants}</td>
                  <td className="py-3 text-blue-400">{js.shortlisted}</td>
                  <td className="py-3 text-emerald-400">{js.selected}</td>
                  <td className="py-3 font-semibold text-cyan-400">{js.avg_match_score}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
