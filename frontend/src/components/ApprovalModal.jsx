import { useState } from 'react'
import { approveTask, rejectTask } from '../api.js'

export default function ApprovalModal({ task, onClose, onResolved }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function handle(action) {
    setBusy(true)
    setError('')
    try {
      if (action === 'approve') await approveTask(task.id)
      else await rejectTask(task.id)
      if (onResolved) onResolved()
      onClose()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
      <div className="bg-navy-800 border border-amber-500/50 rounded-xl p-6 max-w-md w-full">
        <h2 className="text-lg font-bold text-amber-300">Approval Required</h2>
        <p className="text-sm text-slate-300 mt-2">
          This task requires your approval before it can proceed.
        </p>
        <div className="bg-navy-900 rounded-lg p-3 mt-4">
          <p className="text-xs text-slate-400">Goal</p>
          <p className="text-sm text-white mt-1">{task.goal}</p>
          <p className="text-xs text-slate-400 mt-3">Status</p>
          <p className="text-sm text-white mt-1">
            {task.approval_status || task.status} · {task.progress ?? 0}% complete
          </p>
        </div>
        {error && <p className="text-sm text-red-400 mt-3">{error}</p>}
        <div className="flex gap-3 mt-5">
          <button
            onClick={() => handle('approve')}
            disabled={busy}
            className="flex-1 bg-green-600 hover:bg-green-500 disabled:opacity-50 text-white font-medium py-2 rounded-lg"
          >
            {busy ? 'Working…' : 'Approve'}
          </button>
          <button
            onClick={() => handle('reject')}
            disabled={busy}
            className="flex-1 bg-red-600 hover:bg-red-500 disabled:opacity-50 text-white font-medium py-2 rounded-lg"
          >
            {busy ? 'Working…' : 'Reject'}
          </button>
          <button
            onClick={onClose}
            disabled={busy}
            className="px-4 bg-navy-700 hover:bg-navy-600 text-slate-200 font-medium py-2 rounded-lg"
          >
            Later
          </button>
        </div>
      </div>
    </div>
  )
}
