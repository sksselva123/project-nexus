import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getStats, listTasks, llmStatus } from '../api.js'
import StatCard from '../components/StatCard.jsx'
import Charts from '../components/Charts.jsx'

const statusBadge = {
  completed: 'bg-green-500/20 text-green-300',
  pending: 'bg-slate-500/20 text-slate-300',
  running: 'bg-blue-500/20 text-blue-300',
  failed: 'bg-red-500/20 text-red-300',
  awaiting_approval: 'bg-amber-500/20 text-amber-300',
}

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [tasks, setTasks] = useState([])
  const [llm, setLlm] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function load() {
      try {
        const [s, t] = await Promise.all([getStats(), listTasks()])
        setStats(s)
        setTasks(Array.isArray(t) ? t : t.tasks || [])
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
      try {
        setLlm(await llmStatus())
      } catch {
        setLlm(null)
      }
    }
    load()
  }, [])

  if (loading) return <p className="text-slate-400">Loading dashboard…</p>
  if (error) return <p className="text-red-400">Failed to load dashboard: {error}</p>

  const recentTasks = tasks.slice(0, 5)
  const activity = stats?.recent_activity || []

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        {llm && (
          <span className="text-xs px-3 py-1.5 rounded-full bg-navy-800 border border-navy-600 text-slate-200">
            LLM: <span className="font-semibold text-brand-light">{llm.mode}</span>
            {llm.model ? ` · ${llm.model}` : ''}
            {llm.available === false ? ' · unavailable' : ''}
          </span>
        )}
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label="Total Tasks" value={stats?.total_tasks} />
        <StatCard label="Completed" value={stats?.completed_tasks} />
        <StatCard label="Running" value={stats?.running_tasks} />
        <StatCard label="Pending" value={stats?.pending_tasks} />
        <StatCard label="Failed" value={stats?.failed_tasks} />
        <StatCard label="Agents" value={stats?.total_agents} />
        <StatCard label="Files" value={stats?.total_files} />
        <StatCard label="Reports" value={stats?.total_reports} />
      </div>

      <Charts stats={stats} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
          <div className="flex justify-between items-center mb-4">
            <h2 className="font-semibold text-white">Recent Tasks</h2>
            <Link to="/tasks" className="text-sm text-brand-light hover:underline">View all</Link>
          </div>
          {recentTasks.length === 0 ? (
            <p className="text-sm text-slate-500">No tasks yet. Create one in the Command Center.</p>
          ) : (
            <ul className="space-y-2">
              {recentTasks.map((t) => (
                <li key={t.id}>
                  <Link
                    to={`/tasks/${t.id}`}
                    className="flex items-center justify-between gap-2 bg-navy-900 rounded-lg px-3 py-2.5 hover:border-brand border border-transparent"
                  >
                    <span className="text-sm text-slate-200 truncate">{t.goal}</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full shrink-0 ${statusBadge[t.status] || statusBadge.pending}`}>
                      {t.status}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
          <h2 className="font-semibold text-white mb-4">Recent Activity</h2>
          {activity.length === 0 ? (
            <p className="text-sm text-slate-500">No recent activity.</p>
          ) : (
            <ul className="space-y-2">
              {activity.map((a) => (
                <li key={a.id} className="text-sm bg-navy-900 rounded-lg px-3 py-2.5">
                  <span className={`inline-block w-2 h-2 rounded-full mr-2 ${a.level === 'error' ? 'bg-red-500' : a.level === 'warning' ? 'bg-amber-500' : 'bg-green-500'}`} />
                  <span className="text-slate-200">{a.message}</span>
                  {a.created_at && <span className="block text-xs text-slate-500 mt-1 ml-4">{a.created_at}</span>}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  )
}
