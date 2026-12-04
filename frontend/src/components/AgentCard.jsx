const statusColors = {
  active: 'bg-green-500/20 text-green-300',
  idle: 'bg-slate-500/20 text-slate-300',
  busy: 'bg-amber-500/20 text-amber-300',
  offline: 'bg-red-500/20 text-red-300',
}

export default function AgentCard({ agent }) {
  const status = (agent.status || 'idle').toLowerCase()
  return (
    <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
      <div className="flex items-start justify-between">
        <h3 className="text-lg font-semibold text-white">{agent.name}</h3>
        <span className={`text-xs px-2 py-1 rounded-full ${statusColors[status] || statusColors.idle}`}>
          {agent.status || 'idle'}
        </span>
      </div>
      <p className="text-sm text-brand-light font-medium mt-1">{agent.role}</p>
      <p className="text-sm text-slate-400 mt-2">{agent.description}</p>
      <p className="text-xs text-slate-500 mt-4">
        Tasks completed: <span className="text-slate-200 font-semibold">{agent.tasks_completed ?? 0}</span>
      </p>
    </div>
  )
}
