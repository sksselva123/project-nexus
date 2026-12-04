export default function StatCard({ label, value, sub }) {
  return (
    <div className="bg-navy-800 border border-navy-600 rounded-xl p-5">
      <p className="text-sm text-slate-400">{label}</p>
      <p className="text-3xl font-bold text-white mt-1">{value ?? 0}</p>
      {sub ? <p className="text-xs text-slate-500 mt-1">{sub}</p> : null}
    </div>
  )
}
