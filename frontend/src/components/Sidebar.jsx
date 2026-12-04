import { NavLink, useNavigate } from 'react-router-dom'
import { logout } from '../api.js'

const links = [
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/command', label: 'Command Center' },
  { to: '/tasks', label: 'Tasks' },
  { to: '/agents', label: 'Agents' },
  { to: '/files', label: 'Files & Tools' },
]

export default function Sidebar() {
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/login')
  }

  return (
    <aside className="w-64 fixed inset-y-0 left-0 bg-navy-800 border-r border-navy-600 flex flex-col p-5">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-white">
          Project <span className="text-brand-light">Nexus</span>
        </h1>
        <p className="text-xs text-slate-400 mt-1">Autonomous AI Agent Platform</p>
      </div>
      <nav className="flex-1 space-y-2">
        {links.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            className={({ isActive }) =>
              `block px-4 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-brand text-white'
                  : 'text-slate-300 hover:bg-navy-700 hover:text-white'
              }`
            }
          >
            {link.label}
          </NavLink>
        ))}
      </nav>
      <button
        onClick={handleLogout}
        className="w-full px-4 py-2.5 rounded-lg text-sm font-medium bg-navy-700 text-slate-200 hover:bg-red-600 hover:text-white transition-colors"
      >
        Log out
      </button>
    </aside>
  )
}
