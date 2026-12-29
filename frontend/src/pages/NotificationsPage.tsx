import React, { useEffect, useState } from 'react'
import { Bell, CheckCheck } from 'lucide-react'
import { api } from '../services/api'

export const NotificationsPage: React.FC = () => {
  const [items, setItems] = useState<any[]>([])

  const load = async () => {
    const { data } = await api.get('/notifications')
    setItems(data)
  }

  useEffect(() => {
    load()
  }, [])

  const markRead = async (id: number) => {
    await api.patch(`/notifications/${id}/read`)
    load()
  }

  const markAll = async () => {
    await api.post('/notifications/mark-all-read')
    load()
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold">
            <Bell className="h-6 w-6 text-cyan-400" /> Notifications
          </h1>
          <p className="text-sm text-slate-500">Updates on applications, AI rankings, and interviews.</p>
        </div>
        <button onClick={markAll} className="btn-secondary text-xs">
          <CheckCheck className="h-4 w-4" /> Mark All Read
        </button>
      </div>

      <div className="space-y-3">
        {items.length === 0 && <div className="glass-card p-6 text-center text-sm text-slate-500">No notifications yet.</div>}
        {items.map((n) => (
          <div
            key={n.id}
            onClick={() => !n.is_read && markRead(n.id)}
            className={`glass-card cursor-pointer p-4 transition ${!n.is_read ? 'border-blue-500/40 bg-blue-500/5' : 'opacity-75'}`}
          >
            <div className="flex items-center justify-between">
              <div className="font-semibold">{n.title}</div>
              <span className="text-[11px] uppercase text-cyan-400">{n.category}</span>
            </div>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-300">{n.message}</p>
            <div className="mt-1 text-[11px] text-slate-500">
              {n.created_at ? new Date(n.created_at).toLocaleString() : ''}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
