import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { createTask, getTask, runTask, downloadReport } from '../api.js'
import TaskTimeline from '../components/TaskTimeline.jsx'
import LogViewer from '../components/LogViewer.jsx'
import ApprovalModal from '../components/ApprovalModal.jsx'

const EXAMPLE_GOALS = [
  'Research the latest trends in renewable energy and write a summary report',
  'Analyze the uploaded sales CSV and identify the top performing products',
  'Create a marketing plan for launching a new coffee brand',
  'Summarize the key findings from the quarterly financial report',
  'Plan a 3-day team offsite in Lisbon with budget and activities',
]

export default function CommandCenter() {
  const [goal, setGoal] = useState('')
  const [task, setTask] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [running, setRunning] = useState(false)
  const [showApproval, setShowApproval] = useState(false)
  const [reportUrl, setReportUrl] = useState('')
  const pollRef = useRef(null)

  function stopPolling() {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }

  useEffect(() => stopPolling, [])

  async function refreshTask(id) {
    try {
      const fresh = await getTask(id)
      setTask(fresh)
      if (fresh.approval_required && fresh.approval_status !== 'approved') {
        setShowApproval(true)
      }
      if (fresh.status === 'completed' || fresh.status === 'failed') {
        setRunning(false)
        stopPolling()
      }
      return fresh
    } catch (err) {
      setError(err.message)
      return null
    }
  }

  function startPolling(id) {
    stopPolling()
    pollRef.current = setInterval(() => refreshTask(id), 2000)
  }

  async function handleCreate(e) {
    e.preventDefault()
    if (!goal.trim()) return
    setError('')
    setBusy(true)
    setTask(null)
    setReportUrl('')
    try {
      const created = await createTask(goal.trim())
      setTask(created)
      if (created.approval_required) setShowApproval(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleRun() {
    if (!task) return
    setError('')
    setBusy(true)
    try {
      const updated = await runTask(task.id)
      setTask(updated || task)
      setRunning(true)
      startPolling(task.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleDownloadReport(report) {
    try {
      const url = await downloadReport(report.id)
      setReportUrl(url)
      const a = document.createElement('a')
      a.href = url
      a.download = report.filename || report.title || `report-${report.id}`
      a.click()
    } catch (err) {
      setError(err.message)
    }
  }

  const reports = task?.reports || []
  const isRunning = running || task?.status === 'running'

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-white">Command Center</h1>

      <form onSubmit={handleCreate} className="bg-navy-800 border border-navy-600 rounded-xl p-5 space-y-4">
        <label className="block text-sm text-slate-300">What should the agents do?</label>
        <div className="flex gap-3">
          <input
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder="Describe a goal, e.g. Research competitors and write a report…"
            className="flex-1 bg-navy-900 border border-navy-600 rounded-lg px-3 py-2.5 text-white focus:outline-none focus:border-brand"
          />
          <button
            type="submit"
            disabled={busy || !goal.trim()}
            className="bg-brand hover:bg-brand-dark disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-lg"
          >
            {busy ? 'Planning…' : 'Create Task'}
          </button>
        </div>
        <div className="flex flex-wrap gap-2">
          {EXAMPLE_GOALS.map((g) => (
            <button
              key={g}
              type="button"
              onClick={() => setGoal(g)}
              className="text-xs bg-navy-700 hover:bg-navy-600 text-slate-200 px-3 py-1.5 rounded-full text-left"
            >
              {g}
            </button>
          ))}
        </div>
        {error && <p className="text-sm text-red-400">{error}</p>}
      </form>

      {task && (
        <div className="space-y-6">
          <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
            <div className="flex items-start justify-between gap-3 flex-wrap">
              <div>
                <h2 className="font-semibold text-white">{task.goal}</h2>
                <p className="text-sm text-slate-400 mt-1">
                  Status: <span className="text-slate-200">{task.status}</span>
                  {task.type ? ` · Type: ${task.type}` : ''}
                  {task.approval_status ? ` · Approval: ${task.approval_status}` : ''}
                </p>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={handleRun}
                  disabled={busy || isRunning}
                  className="bg-green-600 hover:bg-green-500 disabled:opacity-50 text-white font-medium px-4 py-2 rounded-lg"
                >
                  {isRunning ? 'Running…' : 'Run'}
                </button>
                <Link
                  to={`/tasks/${task.id}`}
                  className="bg-navy-700 hover:bg-navy-600 text-slate-200 font-medium px-4 py-2 rounded-lg"
                >
                  Open detail
                </Link>
              </div>
            </div>
            <div className="mt-4">
              <div className="flex justify-between text-xs text-slate-400 mb-1">
                <span>Progress</span>
                <span>{task.progress ?? 0}%</span>
              </div>
              <div className="w-full bg-navy-900 rounded-full h-2.5">
                <div
                  className="bg-brand h-2.5 rounded-full transition-all"
                  style={{ width: `${Math.min(100, Math.max(0, task.progress ?? 0))}%` }}
                />
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
              <h3 className="font-semibold text-white mb-4">Plan</h3>
              <TaskTimeline subtasks={task.subtasks} />
            </div>
            <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
              <h3 className="font-semibold text-white mb-4">Logs</h3>
              <LogViewer logs={task.logs} />
            </div>
          </div>

          {reports.length > 0 && (
            <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
              <h3 className="font-semibold text-white mb-4">Reports</h3>
              <ul className="space-y-2">
                {reports.map((r) => (
                  <li key={r.id} className="flex items-center justify-between bg-navy-900 rounded-lg px-3 py-2.5">
                    <span className="text-sm text-slate-200">{r.title || r.filename || `Report ${r.id}`}</span>
                    <button
                      onClick={() => handleDownloadReport(r)}
                      className="text-sm text-brand-light hover:underline"
                    >
                      Download
                    </button>
                  </li>
                ))}
              </ul>
              {reportUrl && <p className="text-xs text-slate-500 mt-2">Last download ready in a new tab if the browser blocked the automatic save.</p>}
            </div>
          )}
        </div>
      )}

      {showApproval && task && (
        <ApprovalModal
          task={task}
          onClose={() => setShowApproval(false)}
          onResolved={() => refreshTask(task.id)}
        />
      )}
    </div>
  )
}
