import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { CheckCircle2, FileText, Sparkles, Upload } from 'lucide-react'
import { api } from '../services/api'

export const ResumeUploadPage: React.FC = () => {
  const navigate = useNavigate()
  const [file, setFile] = useState<File | null>(null)
  const [candidateName, setCandidateName] = useState('')
  const [candidateEmail, setCandidateEmail] = useState('')
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState('')

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return
    setError('')
    setUploading(true)
    const fd = new FormData()
    fd.append('file', file)
    if (candidateName) fd.append('candidate_name', candidateName)
    if (candidateEmail) fd.append('candidate_email', candidateEmail)
    try {
      const { data } = await api.post('/resumes/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setResult(data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Resume upload/parsing failed.')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">AI Resume Upload & Parser</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Upload PDF or DOCX resumes. PyMuPDF / python-docx and our NLP taxonomy engine extract structured JSON automatically.
        </p>
      </div>

      <form onSubmit={handleUpload} className="glass-card space-y-5 p-8">
        <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-blue-500/40 bg-blue-500/5 px-6 py-12 text-center transition hover:border-cyan-400 hover:bg-blue-500/10">
          <Upload className="h-10 w-10 text-cyan-400" />
          <div className="mt-3 text-sm font-semibold">
            {file ? file.name : 'Click to select a PDF or DOCX resume (max 10 MB)'}
          </div>
          <div className="mt-1 text-xs text-slate-500">Magic-byte validation & malware-safe filename sanitization enabled</div>
          <input
            type="file"
            accept=".pdf,.docx"
            className="hidden"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
        </label>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium">Candidate Name (optional override)</label>
            <input className="glass-input" value={candidateName} onChange={(e) => setCandidateName(e.target.value)} placeholder="Auto-detected from resume" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium">Candidate Email (optional override)</label>
            <input className="glass-input" type="email" value={candidateEmail} onChange={(e) => setCandidateEmail(e.target.value)} placeholder="Auto-detected from resume" />
          </div>
        </div>

        {error && <div className="rounded-xl bg-rose-500/10 p-3 text-sm text-rose-400">{error}</div>}

        <button type="submit" disabled={!file || uploading} className="btn-primary w-full py-3">
          <Sparkles className="h-4 w-4" /> {uploading ? 'Parsing Resume with AI/NLP...' : 'Upload & Parse Resume'}
        </button>
      </form>

      {result && (
        <div className="glass-card space-y-4 p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-emerald-400">
              <CheckCircle2 className="h-5 w-5" />
              <span className="font-semibold">Parsing {result.parsing_status.toUpperCase()}</span>
            </div>
            <button onClick={() => navigate('/resumes')} className="btn-secondary text-xs">
              <FileText className="h-3.5 w-3.5" /> View All Parsed Resumes
            </button>
          </div>
          {result.parsing_error && <div className="text-sm text-rose-400">{result.parsing_error}</div>}
          {result.parsed_data && (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="rounded-xl border border-slate-200 p-4 dark:border-white/10">
                <div className="text-xs font-semibold uppercase text-slate-500">Extracted Profile</div>
                <div className="mt-2 space-y-1 text-sm">
                  <div><strong>Name:</strong> {result.parsed_data.candidate_name || '—'}</div>
                  <div><strong>Email:</strong> {result.parsed_data.email || '—'}</div>
                  <div><strong>Phone:</strong> {result.parsed_data.phone || '—'}</div>
                  <div><strong>Experience:</strong> {result.parsed_data.total_experience_years} yrs</div>
                  <div><strong>Confidence:</strong> {result.parsed_data.confidence_score}%</div>
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 p-4 dark:border-white/10">
                <div className="text-xs font-semibold uppercase text-slate-500">Extracted Skills</div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {(result.parsed_data.technical_skills_json || []).map((sk: string) => (
                    <span key={sk} className="rounded-lg bg-cyan-500/15 px-2 py-0.5 text-xs font-medium text-cyan-400">{sk}</span>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
