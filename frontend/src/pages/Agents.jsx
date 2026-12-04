import { useEffect, useState } from 'react'
import { listAgents } from '../api.js'
import AgentCard from '../components/AgentCard.jsx'

export default function Agents() {
  const [agents, setAgents] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    listAgents()
      .then((data) => setAgents(Array.isArray(data) ? data : data.agents || []))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <p className="text-slate-400">Loading agents…</p>
  if (error) return <p className="text-red-400">Failed to load agents: {error}</p>

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-white">Agents</h1>
      {agents.length === 0 ? (
        <p className="text-sm text-slate-500">No agents available.</p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {agents.map((agent) => (
            <AgentCard key={agent.id} agent={agent} />
          ))}
        </div>
      )}
    </div>
  )
}
