import { useEffect, useRef } from 'react'

function logText(log) {
  if (typeof log === 'string') return log
  if (log && typeof log === 'object') {
    return log.message || log.text || log.log || JSON.stringify(log)
  }
  return String(log)
}

export default function LogViewer({ logs = [] }) {
  const ref = useRef(null)

  useEffect(() => {
    const el = ref.current
    if (el) el.scrollTop = el.scrollHeight
  }, [logs])

  return (
    <div
      ref={ref}
      className="bg-black/60 border border-navy-600 rounded-lg p-4 h-64 overflow-y-auto font-mono text-xs leading-relaxed text-slate-300"
    >
      {logs.length === 0 ? (
        <p className="text-slate-500">No logs yet.</p>
      ) : (
        logs.map((log, i) => (
          <p key={log.id || i} className="whitespace-pre-wrap break-words">
            <span className="text-slate-500">{log.created_at ? `[${log.created_at}] ` : ''}</span>
            {logText(log)}
          </p>
        ))
      )}
    </div>
  )
}
