import React, { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  BarChart3,
  Bell,
  Briefcase,
  Calendar,
  FileSearch,
  Kanban,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
  Upload,
  Users,
  X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'

export const DashboardLayout: React.FC = () => {
  const { user, logout } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const navigate = useNavigate()
  const [mobileOpen, setMobileOpen] = useState(false)

  const role = user?.role || 'candidate'

  const navItems =
    role === 'super_admin'
      ? [
          { to: '/admin', label: 'Admin Overview', icon: ShieldCheck },
          { to: '/dashboard', label: 'Recruiter Hub', icon: LayoutDashboard },
          { to: '/jobs', label: 'Job Management', icon: Briefcase },
          { to: '/candidates', label: 'Candidates', icon: Users },
          { to: '/ranking', label: 'AI Ranking', icon: Sparkles },
          { to: '/pipeline', label: 'Hiring Pipeline', icon: Kanban },
          { to: '/interviews', label: 'Interviews', icon: Calendar },
          { to: '/analytics', label: 'Analytics', icon: BarChart3 },
          { to: '/resumes/upload', label: 'Resume Parser', icon: Upload },
          { to: '/notifications', label: 'Notifications', icon: Bell },
          { to: '/settings', label: 'Settings', icon: Settings },
        ]
      : role === 'recruiter'
      ? [
          { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
          { to: '/jobs', label: 'Jobs', icon: Briefcase },
          { to: '/resumes/upload', label: 'Resume Upload', icon: Upload },
          { to: '/resumes', label: 'Parsed Resumes', icon: FileSearch },
          { to: '/candidates', label: 'Candidates', icon: Users },
          { to: '/ranking', label: 'AI Ranking', icon: Sparkles },
          { to: '/pipeline', label: 'Hiring Pipeline', icon: Kanban },
          { to: '/interviews', label: 'Interviews', icon: Calendar },
          { to: '/analytics', label: 'Analytics', icon: BarChart3 },
          { to: '/notifications', label: 'Notifications', icon: Bell },
          { to: '/settings', label: 'Settings', icon: Settings },
        ]
      : [
          { to: '/candidate', label: 'My Dashboard', icon: LayoutDashboard },
          { to: '/jobs', label: 'Browse Jobs', icon: Briefcase },
          { to: '/resumes/upload', label: 'Upload Resume', icon: Upload },
          { to: '/resumes', label: 'My Resumes', icon: FileSearch },
          { to: '/interviews', label: 'My Interviews', icon: Calendar },
          { to: '/notifications', label: 'Notifications', icon: Bell },
          { to: '/settings', label: 'Profile & Settings', icon: Settings },
        ]

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <Link to="/" className="flex items-center gap-2.5 px-5 py-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 via-violet-500 to-cyan-400 shadow-lg shadow-blue-500/30">
          <Sparkles className="h-5 w-5 text-white" />
        </div>
        <div>
          <div className="text-base font-bold tracking-tight">TalentPulse</div>
          <div className="text-[10px] font-semibold uppercase tracking-widest text-cyan-500">
            AI ATS Platform
          </div>
        </div>
      </Link>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-2">
        {navItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/resumes'}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                isActive
                  ? 'bg-gradient-to-r from-blue-600/90 to-violet-600/90 text-white shadow-md shadow-blue-500/20'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-white/5 dark:hover:text-white'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-slate-200 p-4 dark:border-white/10">
        <div className="mb-3 rounded-xl bg-slate-100 p-3 dark:bg-white/5">
          <div className="truncate text-sm font-semibold">{user?.full_name}</div>
          <div className="truncate text-xs text-slate-500 dark:text-slate-400">{user?.email}</div>
          <span className="mt-1.5 inline-block rounded-full bg-blue-500/15 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-blue-600 dark:text-cyan-300">
            {role.replace('_', ' ')}
          </span>
        </div>
        <button
          onClick={handleLogout}
          className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 transition hover:bg-rose-500/10 hover:text-rose-500 dark:border-white/10 dark:text-slate-300"
        >
          <LogOut className="h-3.5 w-3.5" /> Sign Out
        </button>
      </div>
    </div>
  )

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900 dark:bg-[#050814] dark:text-slate-100">
      {/* Desktop sidebar */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 border-r border-slate-200 bg-white dark:border-white/10 dark:bg-[#080d1d] lg:block">
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-64 bg-white dark:bg-[#080d1d]">
            <button
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-400 hover:bg-white/10"
            >
              <X className="h-5 w-5" />
            </button>
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200/80 bg-white/80 px-4 backdrop-blur-xl dark:border-white/10 dark:bg-[#070b18]/80 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-white/10 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden text-xs font-medium text-slate-500 dark:text-slate-400 sm:block">
              {user?.organization_name || 'TalentPulse Workspace'}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={toggleTheme}
              title="Toggle theme"
              className="rounded-xl border border-slate-200 bg-white p-2 text-slate-600 transition hover:bg-slate-100 dark:border-white/10 dark:bg-white/5 dark:text-slate-300 dark:hover:bg-white/10"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link
              to="/notifications"
              className="rounded-xl border border-slate-200 bg-white p-2 text-slate-600 transition hover:bg-slate-100 dark:border-white/10 dark:bg-white/5 dark:text-slate-300 dark:hover:bg-white/10"
            >
              <Bell className="h-4 w-4" />
            </Link>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
