import React from 'react'
import { motion } from 'framer-motion'
import { LucideIcon } from 'lucide-react'

interface StatCardProps {
  label: string
  value: string | number
  sublabel?: string
  icon: LucideIcon
  accent?: 'blue' | 'violet' | 'cyan' | 'emerald' | 'amber' | 'rose'
}

const accentMap = {
  blue: 'from-blue-500/20 to-blue-600/5 text-blue-500 border-blue-500/20',
  violet: 'from-violet-500/20 to-violet-600/5 text-violet-400 border-violet-500/20',
  cyan: 'from-cyan-500/20 to-cyan-600/5 text-cyan-400 border-cyan-500/20',
  emerald: 'from-emerald-500/20 to-emerald-600/5 text-emerald-400 border-emerald-500/20',
  amber: 'from-amber-500/20 to-amber-600/5 text-amber-400 border-amber-500/20',
  rose: 'from-rose-500/20 to-rose-600/5 text-rose-400 border-rose-500/20',
}

export const StatCard: React.FC<StatCardProps> = ({
  label,
  value,
  sublabel,
  icon: Icon,
  accent = 'blue',
}) => (
  <motion.div
    initial={{ opacity: 0, y: 12 }}
    animate={{ opacity: 1, y: 0 }}
    className="glass-card p-5"
  >
    <div className="flex items-start justify-between">
      <div>
        <div className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {label}
        </div>
        <div className="mt-2 text-3xl font-bold tracking-tight">{value}</div>
        {sublabel && (
          <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">{sublabel}</div>
        )}
      </div>
      <div className={`rounded-xl border bg-gradient-to-br p-2.5 ${accentMap[accent]}`}>
        <Icon className="h-5 w-5" />
      </div>
    </div>
  </motion.div>
)

export const ScoreBadge: React.FC<{ score: number | null | undefined }> = ({ score }) => {
  if (score === null || score === undefined) {
    return (
      <span className="rounded-full bg-slate-200 px-2.5 py-0.5 text-xs font-medium text-slate-600 dark:bg-white/10 dark:text-slate-400">
        Unscored
      </span>
    )
  }
  const cls =
    score >= 75
      ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border-emerald-500/30'
      : score >= 55
      ? 'bg-amber-500/15 text-amber-600 dark:text-amber-300 border-amber-500/30'
      : 'bg-rose-500/15 text-rose-600 dark:text-rose-300 border-rose-500/30'
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {score.toFixed(1)}%
    </span>
  )
}
