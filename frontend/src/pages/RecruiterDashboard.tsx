import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
  AreaChart, Area,
} from 'recharts'
import { Briefcase, Calendar, CheckCircle2, Plus, Sparkles, TrendingUp, Upload, Users } from 'lucide-react'
import { api } from '../services/api'
import { StatCard } from '../components/ui/StatCard'

export const RecruiterDashboard: React.FC = () => {
  const [data, setData] = useState<any>(null)
  const [jobs, setJobs] = useState<any[]>([])

  useEffect(() => {
    api.get('/analytics/dashboard').then((res) => setData(res.data)).catch(() => {})
    api.get('/jobs').then((res) => setJobs(res.data)).catch(() => {})
  }, [])

  const k = data?.kpis

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Recruiter Command Center</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Real-time overview of open vacancies, AI candidate pipeline, and upcoming interviews.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/resumes/upload" className="btn-secondary"><Upload className="h-4 w-4" /> Upload Resume</Link>
          <Link to="/jobs/new" className="btn-primary"><Plus className="h-4 w-4" /> Post New Job</Link>
        </div>
      </div>

      {k && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard label="Active Vacancies" value={k.active_jobs} sublabel={`${k.total_jobs} total postings`} icon={Briefcase} accent="blue" />
          <StatCard label="Total Applicants" value={k.total_applicants} sublabel={`${k.shortlisted_candidates} shortlisted`} icon={Users} accent="violet" />
          <StatCard label="Interviews Scheduled" value={k.interviews_scheduled} sublabel={`${k.interview_success_rate_percent}% positive rate`} icon={Calendar} accent="cyan" />
          <StatCard label="Selected Hires" value={k.selected_candidates} sublabel={`${k.conversion_rate_percent}% conversion`} icon={CheckCircle2} accent="emerald" />
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="glass-card p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold">Recruitment Funnel</h2>
            <span className="text-xs text-slate-500">Live stages</span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.funnel || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                <XAxis dataKey="stage" tick={{ fontSize: 10, fill: '#94a3b8' }} interval={0} angle={-20} textAnchor="end" height={55} />
                <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 12 }} />
                <Bar dataKey="count" fill="#3b82f6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-base font-semibold">
              <TrendingUp className="h-4 w-4 text-cyan-400" /> Application Trends
            </h2>
            <span className="text-xs text-slate-500">Avg hire: {k?.avg_time_to_hire_days ?? 0}d</span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data?.monthly_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 12 }} />
                <Area type="monotone" dataKey="applications" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.2} />
                <Area type="monotone" dataKey="shortlisted" stroke="#8b5cf6" fill="#8b5cf6" fillOpacity={0.2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="glass-card p-6">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-base font-semibold">Active Job Postings</h2>
          <Link to="/ranking" className="flex items-center gap-1 text-xs font-semibold text-cyan-500 hover:underline">
            <Sparkles className="h-3.5 w-3.5" /> Open AI Candidate Ranking
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500 dark:border-white/10">
                <th className="py-2.5">Title</th>
                <th className="py-2.5">Department</th>
                <th className="py-2.5">Location</th>
                <th className="py-2.5">Applicants</th>
                <th className="py-2.5">Actions</th>
              </tr>
            </thead>
            <tbody>
              {jobs.slice(0, 6).map((j) => (
                <tr key={j.id} className="border-b border-slate-100 dark:border-white/5">
                  <td className="py-3 font-medium">
                    <Link to={`/jobs/${j.id}`} className="hover:text-cyan-400">{j.title}</Link>
                  </td>
                  <td className="py-3 text-xs text-slate-500">{j.department}</td>
                  <td className="py-3 text-xs text-slate-500">{j.location}</td>
                  <td className="py-3 font-semibold">{j.applicant_count}</td>
                  <td className="py-3">
                    <Link to={`/ranking?jobId=${j.id}`} className="rounded-lg bg-violet-500/15 px-2.5 py-1 text-xs font-medium text-violet-400 hover:bg-violet-500/25">
                      Rank Candidates
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
