import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from 'recharts'

const COLORS = ['#22c55e', '#94a3b8', '#2563eb', '#ef4444', '#f59e0b']
const STATUS_COLORS = {
  completed: '#22c55e',
  pending: '#94a3b8',
  running: '#2563eb',
  failed: '#ef4444',
  awaiting_approval: '#f59e0b',
}

function EmptyState({ label }) {
  return (
    <div className="h-64 flex items-center justify-center text-sm text-slate-500">
      No {label} data yet.
    </div>
  )
}

function Card({ title, children }) {
  return (
    <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
      <h3 className="text-sm font-semibold text-slate-200 mb-4">{title}</h3>
      {children}
    </div>
  )
}

export function DailyTasksChart({ data = [] }) {
  const rows = Array.isArray(data) ? data : []
  return (
    <Card title="Daily Tasks">
      {rows.length === 0 ? (
        <EmptyState label="daily task" />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={rows}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e3a5f" />
              <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
              <Tooltip
                contentStyle={{ backgroundColor: '#0f1e3d', border: '1px solid #1e3a5f', borderRadius: 8 }}
                labelStyle={{ color: '#f1f5f9' }}
              />
              <Bar dataKey="count" fill="#2563eb" name="Tasks" radius={[4, 4, 0, 0]} />
              <Bar dataKey="completed" fill="#22c55e" name="Completed" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

export function TasksByStatusChart({ data = {} }) {
  const rows = Array.isArray(data)
    ? data.filter((r) => r && typeof r.count === 'number').map((r) => ({ name: r.status, value: r.count }))
    : Object.entries(data || {})
        .filter(([, v]) => typeof v === 'number')
        .map(([name, value]) => ({ name, value }))
  return (
    <Card title="Tasks by Status">
      {rows.length === 0 || rows.every((r) => r.value === 0) ? (
        <EmptyState label="task status" />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={rows} dataKey="value" nameKey="name" outerRadius={85} label>
                {rows.map((entry) => (
                  <Cell key={entry.name} fill={STATUS_COLORS[entry.name] || '#2563eb'} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ backgroundColor: '#0f1e3d', border: '1px solid #1e3a5f', borderRadius: 8 }}
              />
              <Legend formatter={(v) => <span style={{ color: '#cbd5e1' }}>{v}</span>} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

export function TasksByAgentChart({ data = [] }) {
  const rows = Array.isArray(data) ? data : []
  return (
    <Card title="Tasks by Agent">
      {rows.length === 0 ? (
        <EmptyState label="agent task" />
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={rows} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#1e3a5f" />
              <XAxis type="number" stroke="#94a3b8" fontSize={12} allowDecimals={false} />
              <YAxis type="category" dataKey="agent" stroke="#94a3b8" fontSize={12} width={120} />
              <Tooltip
                contentStyle={{ backgroundColor: '#0f1e3d', border: '1px solid #1e3a5f', borderRadius: 8 }}
                labelStyle={{ color: '#f1f5f9' }}
              />
              <Bar dataKey="count" fill="#2563eb" name="Tasks" radius={[0, 4, 4, 0]}>
                {rows.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}

export default function Charts({ stats }) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <DailyTasksChart data={stats?.daily_tasks} />
      <TasksByStatusChart data={stats?.tasks_by_status} />
      <div className="lg:col-span-2">
        <TasksByAgentChart data={stats?.tasks_by_agent} />
      </div>
    </div>
  )
}
