import React, { useEffect, useState } from 'react'
import { CheckCircle2, FileText, Save, Trash2 } from 'lucide-react'
import { api } from '../services/api'

export const ResumeResultsPage: React.FC = () => {
  const [resumes, setResumes] = useState<any[]>([])
  const [selected, setSelected] = useState<any>(null)
  const [editSkills, setEditSkills] = useState('')
  const [editName, setEditName] = useState('')
  const [editExp, setEditExp] = useState(0)
  const [savedMsg, setSavedMsg] = useState('')

  const load = async () => {
    const { data } = await api.get('/resumes')
    setResumes(data)
    if (data.length > 0 && !selected) selectResume(data[0])
  }

  useEffect(() => {
    load()
  }, [])

  const selectResume = (r: any) => {
    setSelected(r)
    setSavedMsg('')
    setEditName(r.parsed_data?.candidate_name || '')
    setEditExp(r.parsed_data?.total_experience_years || 0)
    setEditSkills((r.parsed_data?.technical_skills_json || []).join(', '))
  }

  const saveCorrections = async () => {
    if (!selected) return
    await api.patch(`/resumes/${selected.id}/parsed`, {
      candidate_name: editName,
      total_experience_years: Number(editExp),
      technical_skills_json: editSkills.split(',').map((s) => s.trim()).filter(Boolean),
    })
    setSavedMsg('Corrections saved & marked as human-reviewed.')
    load()
  }

  const deleteResume = async (id: number) => {
    if (!confirm('Delete this resume?')) return
    await api.delete(`/resumes/${id}`)
    setSelected(null)
    load()
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Resume Parsing Results</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Inspect structured JSON extracted by the NLP engine and apply recruiter corrections.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="glass-card space-y-2 p-4">
          {resumes.map((r) => (
            <button
              key={r.id}
              onClick={() => selectResume(r)}
              className={`w-full rounded-xl border p-3 text-left transition ${
                selected?.id === r.id
                  ? 'border-blue-500 bg-blue-500/10'
                  : 'border-slate-200 hover:bg-slate-100 dark:border-white/10 dark:hover:bg-white/5'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-1.5 truncate text-sm font-medium">
                  <FileText className="h-4 w-4 text-cyan-400" /> {r.original_filename}
                </span>
                <span className="text-[10px] uppercase text-emerald-400">{r.parsing_status}</span>
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {r.candidate_name} • Confidence {r.parsed_data?.confidence_score ?? 0}%
              </div>
            </button>
          ))}
        </div>

        <div className="glass-card p-6 lg:col-span-2">
          {!selected ? (
            <p className="text-sm text-slate-500">Select a resume to review parsed JSON.</p>
          ) : (
            <div className="space-y-5">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-bold">{selected.original_filename}</h2>
                  <p className="text-xs text-slate-500">
                    {selected.parsed_data?.is_reviewed_by_human ? 'Human-reviewed' : 'Pending review'} • {selected.file_type.toUpperCase()}
                  </p>
                </div>
                <button onClick={() => deleteResume(selected.id)} className="rounded-lg p-2 text-rose-400 hover:bg-rose-500/10">
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>

              {savedMsg && (
                <div className="flex items-center gap-2 rounded-xl bg-emerald-500/15 p-3 text-xs text-emerald-400">
                  <CheckCircle2 className="h-4 w-4" /> {savedMsg}
                </div>
              )}

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-medium">Parsed Candidate Name</label>
                  <input className="glass-input" value={editName} onChange={(e) => setEditName(e.target.value)} />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">Years of Experience</label>
                  <input type="number" step="0.5" className="glass-input" value={editExp} onChange={(e) => setEditExp(Number(e.target.value))} />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Extracted Technical Skills (editable)</label>
                <textarea rows={2} className="glass-input" value={editSkills} onChange={(e) => setEditSkills(e.target.value)} />
              </div>
              <button onClick={saveCorrections} className="btn-primary text-xs">
                <Save className="h-3.5 w-3.5" /> Save Corrections
              </button>

              <div>
                <div className="mb-1 text-xs font-semibold uppercase text-slate-500">Structured JSON Output</div>
                <pre className="max-h-72 overflow-auto rounded-xl bg-[#050814] p-4 text-xs text-cyan-300">
                  {JSON.stringify(selected.parsed_data, null, 2)}
                </pre>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
