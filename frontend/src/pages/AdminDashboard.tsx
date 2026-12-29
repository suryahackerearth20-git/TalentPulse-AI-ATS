import React, { useEffect, useState } from 'react'
import { Building2, Briefcase, Calendar, FileCheck, Shield, Users, Plus } from 'lucide-react'
import { api } from '../services/api'
import { StatCard } from '../components/ui/StatCard'

export const AdminDashboard: React.FC = () => {
  const [overview, setOverview] = useState<any>(null)
  const [orgs, setOrgs] = useState<any[]>([])
  const [users, setUsers] = useState<any[]>([])
  const [logs, setLogs] = useState<any[]>([])
  const [newOrg, setNewOrg] = useState({ name: '', industry: 'Technology' })

  const load = async () => {
    const [ov, o, u, l] = await Promise.all([
      api.get('/admin/overview'),
      api.get('/admin/organizations'),
      api.get('/admin/users'),
      api.get('/admin/audit-logs?limit=25'),
    ])
    setOverview(ov.data)
    setOrgs(o.data)
    setUsers(u.data)
    setLogs(l.data)
  }

  useEffect(() => {
    load()
  }, [])

  const createOrg = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newOrg.name.trim()) return
    await api.post('/admin/organizations', newOrg)
    setNewOrg({ name: '', industry: 'Technology' })
    load()
  }

  const toggleUser = async (id: number, current: boolean) => {
    await api.patch(`/admin/users/${id}/status`, { is_active: !current })
    load()
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Super Admin Console</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Platform governance, multi-tenant organizations, user permissions, and audit monitoring.
        </p>
      </div>

      {overview && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard label="Organizations" value={overview.total_organizations} icon={Building2} accent="violet" />
          <StatCard label="Total Users" value={overview.total_users} sublabel={`${overview.total_recruiters} recruiters`} icon={Users} accent="blue" />
          <StatCard label="Jobs & Apps" value={overview.total_jobs} sublabel={`${overview.total_applications} applications`} icon={Briefcase} accent="cyan" />
          <StatCard label="Audit Events" value={overview.total_audit_events} sublabel={`${overview.total_interviews} interviews`} icon={Shield} accent="emerald" />
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Organizations */}
        <div className="glass-card p-6">
          <h2 className="mb-4 flex items-center gap-2 text-lg font-semibold">
            <Building2 className="h-5 w-5 text-violet-400" /> Organizations
          </h2>
          <form onSubmit={createOrg} className="mb-4 flex gap-2">
            <input className="glass-input" placeholder="New org name" value={newOrg.name} onChange={(e) => setNewOrg({ ...newOrg, name: e.target.value })} />
            <button type="submit" className="btn-primary shrink-0"><Plus className="h-4 w-4" /> Add</button>
          </form>
          <div className="space-y-2">
            {orgs.map((o) => (
              <div key={o.id} className="flex items-center justify-between rounded-xl border border-slate-200 p-3 dark:border-white/10">
                <div>
                  <div className="font-semibold">{o.name}</div>
                  <div className="text-xs text-slate-500">{o.industry} • {o.user_count} users • {o.job_count} jobs</div>
                </div>
                <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-medium text-emerald-500">
                  {o.is_active ? 'Active' : 'Inactive'}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Users */}
        <div className="glass-card p-6">
          <h2 className="mb-4 flex items-center gap-2 text-lg font-semibold">
            <Users className="h-5 w-5 text-blue-400" /> System Users
          </h2>
          <div className="max-h-80 space-y-2 overflow-y-auto pr-1">
            {users.map((u) => (
              <div key={u.id} className="flex items-center justify-between rounded-xl border border-slate-200 p-3 dark:border-white/10">
                <div className="min-w-0">
                  <div className="truncate font-medium">{u.full_name}</div>
                  <div className="truncate text-xs text-slate-500">{u.email} • <span className="uppercase">{u.role}</span></div>
                </div>
                <button
                  onClick={() => toggleUser(u.id, u.is_active)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
                    u.is_active
                      ? 'bg-emerald-500/15 text-emerald-500 hover:bg-rose-500/15 hover:text-rose-400'
                      : 'bg-rose-500/15 text-rose-400 hover:bg-emerald-500/15 hover:text-emerald-400'
                  }`}
                >
                  {u.is_active ? 'Active' : 'Disabled'}
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Audit Logs */}
      <div className="glass-card p-6">
        <h2 className="mb-4 flex items-center gap-2 text-lg font-semibold">
          <FileCheck className="h-5 w-5 text-cyan-400" /> Recent Security & Activity Audit Logs
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500 dark:border-white/10">
                <th className="py-2.5">Action</th>
                <th className="py-2.5">Actor</th>
                <th className="py-2.5">Resource</th>
                <th className="py-2.5">Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id} className="border-b border-slate-100 dark:border-white/5">
                  <td className="py-2.5 font-mono text-xs text-cyan-500">{l.action}</td>
                  <td className="py-2.5 text-xs">{l.actor_email || 'system'}</td>
                  <td className="py-2.5 text-xs">{l.resource_type} #{l.resource_id}</td>
                  <td className="py-2.5 text-xs text-slate-500">{l.created_at ? new Date(l.created_at).toLocaleString() : '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
