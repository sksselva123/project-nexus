import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getTask, runTask, downloadReport } from '../api.js'
import TaskTimeline from '../components/TaskTimeline.jsx'
import LogViewer from '../components/LogViewer.jsx'
import ApprovalModal from '../components/ApprovalModal.jsx'

export default function TaskDetail() {
  const { id } = useParams()
  const [task, setTask] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [showApproval, setShowApproval] = useState(false)

  async function load() {
    try {
      const data = await getTask(id)
      setTask(data)
      if (data.approval_required && data.approval_status !== 'approved') setShowApproval(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id])

  async function handleRun() {
    setBusy(true)
    setError('')
    try {
      const updated = await runTask(id)
      setTask(updated || task)
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleDownloadReport(report) {
    try {
      const url = await downloadReport(report.id)
      const a = document.createElement('a')
      a.href = url
      a.download = report.filename || report.title || `report-${report.id}`
      a.click()
    } catch (err) {
      setError(err.message)
    }
  }

  if (loading) return <p className="text-slate-400">Loading task…</p>
  if (error && !task) return <p className="text-red-400">Failed to load task: {error}</p>
  if (!task) return <p className="text-slate-500">Task not found.</p>

  const reports = task.reports || []

  return (
    <div className="space-y-6">
      <Link to="/tasks" className="text-sm text-brand-light hover:underline">← Back to tasks</Link>
      <div className="flex items-start justify-between gap-3 flex-wrap">
        <div>
          <h1 className="text-2xl font-bold text-white">{task.goal}</h1>
          <p className="text-sm text-slate-400 mt-1">
            Status: {task.status}
            {task.type ? ` · Type: ${task.type}` : ''}
            {task.approval_status ? ` · Approval: ${task.approval_status}` : ''}
          </p>
        </div>
        <button
          onClick={handleRun}
          disabled={busy || task.status === 'running'}
          className="bg-green-600 hover:bg-green-500 disabled:opacity-50 text-white font-medium px-4 py-2 rounded-lg"
        >
          {task.status === 'running' ? 'Running…' : 'Run'}
        </button>
      </div>
      {error && <p className="text-sm text-red-400">{error}</p>}

      <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
        <div className="flex justify-between text-xs text-slate-400 mb-1">
          <span>Progress</span>
          <span>{task.progress ?? 0}%</span>
        </div>
        <div className="w-full bg-navy-900 rounded-full h-2.5">
          <div className="bg-brand h-2.5 rounded-full" style={{ width: `${Math.min(100, Math.max(0, task.progress ?? 0))}%` }} />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
          <h2 className="font-semibold text-white mb-4">Plan</h2>
          <TaskTimeline subtasks={task.subtasks} />
        </div>
        <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
          <h2 className="font-semibold text-white mb-4">Logs</h2>
          <LogViewer logs={task.logs} />
        </div>
      </div>

      {reports.length > 0 && (
        <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
          <h2 className="font-semibold text-white mb-4">Reports</h2>
          <ul className="space-y-2">
            {reports.map((r) => (
              <li key={r.id} className="flex items-center justify-between bg-navy-900 rounded-lg px-3 py-2.5">
                <span className="text-sm text-slate-200">{r.title || r.filename || `Report ${r.id}`}</span>
                <button onClick={() => handleDownloadReport(r)} className="text-sm text-brand-light hover:underline">
                  Download
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {showApproval && (
        <ApprovalModal task={task} onClose={() => setShowApproval(false)} onResolved={load} />
      )}
    </div>
  )
}
