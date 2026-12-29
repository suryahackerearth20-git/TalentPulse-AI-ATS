import React from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  ArrowRight,
  BarChart3,
  Brain,
  CheckCircle2,
  FileText,
  Kanban,
  ShieldCheck,
  Sparkles,
  Users,
} from 'lucide-react'

export const LandingPage: React.FC = () => {
  const features = [
    {
      icon: FileText,
      title: 'AI Resume Parsing',
      desc: 'Extract structured JSON from PDF & DOCX resumes using PyMuPDF, python-docx, and categorized NLP skill extraction.',
    },
    {
      icon: Brain,
      title: 'Explainable NLP Matching',
      desc: 'Semantic similarity, skill weighting, experience & education scoring — strictly excluding protected attributes.',
    },
    {
      icon: Kanban,
      title: 'Live Hiring Pipeline',
      desc: '8-stage Kanban workflow with drag-and-drop transitions, recruiter notes, rejection reasons, and WebSocket sync.',
    },
    {
      icon: Users,
      title: 'Interview Orchestration',
      desc: 'Schedule online/offline interviews, assign panels, capture structured scorecards, and synthesize AI feedback.',
    },
    {
      icon: BarChart3,
      title: 'Executive Analytics',
      desc: 'Track funnel conversion, time-to-hire, skill distribution, job performance, and hiring velocity in real time.',
    },
    {
      icon: ShieldCheck,
      title: 'Enterprise Security',
      desc: 'JWT auth, RBAC across 3 roles, organization data isolation, secure file validation, audit logs, and GDPR controls.',
    },
  ]

  return (
    <div className="min-h-screen bg-[#050814] text-slate-100">
      {/* Glow accents */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute -left-40 -top-40 h-96 w-96 rounded-full bg-blue-600/20 blur-[120px]" />
        <div className="absolute right-0 top-20 h-96 w-96 rounded-full bg-violet-600/20 blur-[120px]" />
        <div className="absolute bottom-0 left-1/3 h-80 w-80 rounded-full bg-cyan-500/15 blur-[120px]" />
      </div>

      {/* Navbar */}
      <nav className="relative z-10 mx-auto flex max-w-7xl items-center justify-between px-6 py-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 via-violet-500 to-cyan-400 shadow-lg shadow-blue-500/30">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <span className="text-lg font-bold tracking-tight">TalentPulse AI</span>
        </div>
        <div className="flex items-center gap-3">
          <Link to="/jobs" className="px-4 py-2 text-sm text-slate-300 transition hover:text-white">
            Open Roles
          </Link>
          <Link to="/login" className="btn-secondary">
            Sign In
          </Link>
          <Link to="/register" className="btn-primary">
            Get Started <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="relative z-10 mx-auto max-w-7xl px-6 pb-20 pt-16 text-center">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          className="mx-auto inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-4 py-1.5 text-xs font-medium text-cyan-300"
        >
          <Sparkles className="h-3.5 w-3.5" /> Explainable NLP • Human-in-the-Loop Hiring
        </motion.div>
        <motion.h1
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.08 }}
          className="mx-auto mt-6 max-w-4xl text-5xl font-extrabold tracking-tight sm:text-6xl"
        >
          Hire Exceptional Talent with{' '}
          <span className="bg-gradient-to-r from-blue-400 via-violet-400 to-cyan-300 bg-clip-text text-transparent">
            AI-Powered Precision
          </span>
        </motion.h1>
        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.16 }}
          className="mx-auto mt-6 max-w-2xl text-lg text-slate-400"
        >
          End-to-end Recruitment & Applicant Tracking System combining real PDF/DOCX resume parsing,
          semantic candidate ranking, Kanban pipelines, interview scheduling, and hiring analytics.
        </motion.p>
        <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
          <Link to="/login" className="btn-primary px-7 py-3.5 text-base">
            Launch Platform <ArrowRight className="h-4 w-4" />
          </Link>
          <Link to="/jobs" className="btn-secondary px-7 py-3.5 text-base">
            Browse Open Jobs
          </Link>
        </div>

        <div className="mx-auto mt-14 grid max-w-4xl grid-cols-1 gap-4 rounded-2xl border border-white/10 bg-[#0a1020]/70 p-6 backdrop-blur-xl sm:grid-cols-3">
          {[
            ['19 Tables', 'Normalized PostgreSQL + Alembic'],
            ['0–100 Score', 'Explainable NLP Matching Engine'],
            ['3 Roles', 'Super Admin, Recruiter, Candidate'],
          ].map(([big, sub]) => (
            <div key={big} className="text-center">
              <div className="text-2xl font-bold text-white">{big}</div>
              <div className="mt-1 text-xs text-slate-400">{sub}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section className="relative z-10 mx-auto max-w-7xl px-6 pb-24">
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {features.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="glass-card border-white/10 bg-[#0c1326]/70 p-6 transition hover:border-blue-500/40">
              <div className="mb-4 inline-flex rounded-xl bg-gradient-to-br from-blue-500/20 to-violet-500/20 p-3 text-cyan-300">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-semibold text-white">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">{desc}</p>
            </div>
          ))}
        </div>

        <div className="mt-16 flex flex-wrap items-center justify-center gap-6 text-xs text-slate-400">
          {['Protected characteristics excluded', 'Human override documented', 'Audit-logged decisions', 'GDPR deletion controls'].map((item) => (
            <span key={item} className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-400" /> {item}
            </span>
          ))}
        </div>
      </section>
    </div>
  )
}
