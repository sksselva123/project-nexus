import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listTasks } from '../api.js'

const FILTERS = ['all', 'pending', 'running', 'completed', 'failed', 'awaiting_approval']

const statusBadge = {
  completed: 'bg-green-500/20 text-green-300',
  pending: 'bg-slate-500/20 text-slate-300',
  running: 'bg-blue-500/20 text-blue-300',
  failed: 'bg-red-500/20 text-red-300',
  awaiting_approval: 'bg-amber-500/20 text-amber-300',
}

export default function Tasks() {
  const [tasks, setTasks] = useState([])
  const [filter, setFilter] = useState('all')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    listTasks()
      .then((data) => setTasks(Array.isArray(data) ? data : data.tasks || []))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  const filtered = filter === 'all' ? tasks : tasks.filter((t) => t.status === filter)

  if (loading) return <p className="text-slate-400">Loading tasks…</p>
  if (error) return <p className="text-red-400">Failed to load tasks: {error}</p>

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <h1 className="text-2xl font-bold text-white">Tasks</h1>
        <Link to="/command" className="bg-brand hover:bg-brand-dark text-white text-sm font-medium px-4 py-2 rounded-lg">
          New Task
        </Link>
      </div>

      <div className="flex flex-wrap gap-2">
        {FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`text-sm px-3 py-1.5 rounded-full capitalize ${
              filter === f ? 'bg-brand text-white' : 'bg-navy-800 text-slate-300 hover:bg-navy-700'
            }`}
          >
            {f.replace('_', ' ')}
          </button>
        ))}
      </div>

      {filtered.length === 0 ? (
        <p className="text-sm text-slate-500">No tasks match this filter.</p>
      ) : (
        <div className="space-y-3">
          {filtered.map((t) => (
            <Link
              key={t.id}
              to={`/tasks/${t.id}`}
              className="block bg-navy-800 border border-navy-600 rounded-xl p-5 hover:border-brand"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="font-medium text-white truncate">{t.goal}</p>
                  <p className="text-xs text-slate-400 mt-1">
                    {t.type ? `${t.type} · ` : ''}{t.subtasks?.length ?? 0} subtasks · {t.progress ?? 0}% complete
                  </p>
                </div>
                <span className={`text-xs px-2 py-1 rounded-full shrink-0 ${statusBadge[t.status] || statusBadge.pending}`}>
                  {t.status}
                </span>
              </div>
              <div className="w-full bg-navy-900 rounded-full h-2 mt-3">
                <div className="bg-brand h-2 rounded-full" style={{ width: `${Math.min(100, Math.max(0, t.progress ?? 0))}%` }} />
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
