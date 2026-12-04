const statusColors = {
  completed: 'bg-green-500',
  running: 'bg-blue-500 animate-pulse',
  pending: 'bg-slate-500',
  failed: 'bg-red-500',
  awaiting_approval: 'bg-amber-500',
}

const statusText = {
  completed: 'text-green-300',
  running: 'text-blue-300',
  pending: 'text-slate-300',
  failed: 'text-red-300',
  awaiting_approval: 'text-amber-300',
}

export default function TaskTimeline({ subtasks = [] }) {
  if (!subtasks || subtasks.length === 0) {
    return <p className="text-sm text-slate-500">No subtasks planned yet.</p>
  }
  const sorted = [...subtasks].sort((a, b) => (a.order_index ?? 0) - (b.order_index ?? 0))
  return (
    <ol className="relative border-l border-navy-600 ml-2 space-y-5">
      {sorted.map((sub) => (
        <li key={sub.id} className="ml-5">
          <span
            className={`absolute -left-2 mt-1.5 h-3.5 w-3.5 rounded-full ${statusColors[sub.status] || statusColors.pending}`}
          />
          <div className="bg-navy-800 border border-navy-600 rounded-lg p-3">
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm font-medium text-white">{sub.title}</p>
              <span className={`text-xs font-medium ${statusText[sub.status] || statusText.pending}`}>
                {sub.status}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Agent: {sub.agent || '—'}
              {sub.depends_on ? ` · Depends on subtask #${sub.depends_on}` : ' · No dependencies'}
            </p>
          </div>
        </li>
      ))}
    </ol>
  )
}
