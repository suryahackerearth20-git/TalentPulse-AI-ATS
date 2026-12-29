import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowLeft, Plus } from 'lucide-react'
import { api } from '../services/api'

export const CreateJobPage: React.FC = () => {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    title: '',
    department: 'Engineering',
    location: 'Remote',
    employment_type: 'Full-time',
    salary_range: '',
    min_experience_years: 2,
    education_requirement: "Bachelor's in Computer Science",
    description: '',
    responsibilities: '',
    required_skills: 'Python, FastAPI, PostgreSQL',
    preferred_skills: 'Docker, Redis, NLP',
    is_published: true,
  })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const payload = {
        ...form,
        min_experience_years: Number(form.min_experience_years),
        required_skills: form.required_skills.split(',').map((s) => s.trim()).filter(Boolean),
        preferred_skills: form.preferred_skills.split(',').map((s) => s.trim()).filter(Boolean),
        status: form.is_published ? 'active' : 'draft',
      }
      const { data } = await api.post('/jobs', payload)
      navigate(`/jobs/${data.id}`)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create job.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <button onClick={() => navigate(-1)} className="flex items-center gap-1.5 text-sm text-slate-500 hover:text-white">
        <ArrowLeft className="h-4 w-4" /> Back
      </button>

      <div className="glass-card p-8">
        <h1 className="text-2xl font-bold">Create Job Vacancy</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Define required & preferred skills so our NLP matcher scores applicants accurately.
        </p>

        {error && <div className="mt-4 rounded-xl bg-rose-500/10 p-3 text-sm text-rose-400">{error}</div>}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Job Title *</label>
              <input required className="glass-input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Senior AI Engineer" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Department</label>
              <input className="glass-input" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Location</label>
              <input className="glass-input" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Employment Type</label>
              <select className="glass-input" value={form.employment_type} onChange={(e) => setForm({ ...form, employment_type: e.target.value })}>
                <option>Full-time</option>
                <option>Part-time</option>
                <option>Contract</option>
                <option>Internship</option>
                <option>Remote</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Min Experience (years)</label>
              <input type="number" step="0.5" min="0" className="glass-input" value={form.min_experience_years} onChange={(e) => setForm({ ...form, min_experience_years: Number(e.target.value) })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Salary Range</label>
              <input className="glass-input" value={form.salary_range} onChange={(e) => setForm({ ...form, salary_range: e.target.value })} placeholder="₹25L - ₹40L / yr" />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium">Education Requirement</label>
            <input className="glass-input" value={form.education_requirement} onChange={(e) => setForm({ ...form, education_requirement: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Required Skills (comma-separated) *</label>
            <input required className="glass-input" value={form.required_skills} onChange={(e) => setForm({ ...form, required_skills: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Preferred Skills (comma-separated)</label>
            <input className="glass-input" value={form.preferred_skills} onChange={(e) => setForm({ ...form, preferred_skills: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Job Description *</label>
            <textarea required rows={4} className="glass-input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Responsibilities</label>
            <textarea rows={3} className="glass-input" value={form.responsibilities} onChange={(e) => setForm({ ...form, responsibilities: e.target.value })} />
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.is_published} onChange={(e) => setForm({ ...form, is_published: e.target.checked })} />
            Publish immediately
          </label>
          <button type="submit" disabled={loading} className="btn-primary w-full py-3">
            <Plus className="h-4 w-4" /> {loading ? 'Creating...' : 'Create Job Posting'}
          </button>
        </form>
      </div>
    </div>
  )
}
