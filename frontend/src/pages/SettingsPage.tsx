import React, { useState } from 'react'
import { CheckCircle2, KeyRound, User } from 'lucide-react'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'

export const SettingsPage: React.FC = () => {
  const { user, refreshUser } = useAuth()
  const [fullName, setFullName] = useState(user?.full_name || '')
  const [phone, setPhone] = useState(user?.phone || '')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')

  const updateProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    setMsg(''); setErr('')
    try {
      await api.patch('/auth/me', { full_name: fullName, phone })
      await refreshUser()
      setMsg('Profile updated successfully.')
    } catch (e: any) {
      setErr(e.response?.data?.detail || 'Update failed.')
    }
  }

  const updatePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setMsg(''); setErr('')
    try {
      await api.post('/auth/change-password', { current_password: currentPassword, new_password: newPassword })
      setCurrentPassword(''); setNewPassword('')
      setMsg('Password changed successfully.')
    } catch (e: any) {
      setErr(e.response?.data?.detail || 'Password change failed.')
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Profile & Settings</h1>
        <p className="text-sm text-slate-500">Manage your account information and security credentials.</p>
      </div>

      {msg && (
        <div className="flex items-center gap-2 rounded-xl bg-emerald-500/15 p-3 text-sm text-emerald-400">
          <CheckCircle2 className="h-4 w-4" /> {msg}
        </div>
      )}
      {err && <div className="rounded-xl bg-rose-500/15 p-3 text-sm text-rose-400">{err}</div>}

      <form onSubmit={updateProfile} className="glass-card space-y-4 p-6">
        <h2 className="flex items-center gap-2 text-base font-semibold"><User className="h-4 w-4 text-blue-400" /> Account Details</h2>
        <div>
          <label className="mb-1 block text-xs font-medium">Full Name</label>
          <input className="glass-input" value={fullName} onChange={(e) => setFullName(e.target.value)} />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">Phone</label>
          <input className="glass-input" value={phone} onChange={(e) => setPhone(e.target.value)} />
        </div>
        <button type="submit" className="btn-primary text-xs">Save Profile</button>
      </form>

      <form onSubmit={updatePassword} className="glass-card space-y-4 p-6">
        <h2 className="flex items-center gap-2 text-base font-semibold"><KeyRound className="h-4 w-4 text-violet-400" /> Change Password</h2>
        <div>
          <label className="mb-1 block text-xs font-medium">Current Password</label>
          <input type="password" required className="glass-input" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium">New Password</label>
          <input type="password" minLength={6} required className="glass-input" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
        </div>
        <button type="submit" className="btn-secondary text-xs">Update Password</button>
      </form>
    </div>
  )
}
