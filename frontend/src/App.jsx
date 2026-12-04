import { Routes, Route, Navigate, Outlet, useLocation } from 'react-router-dom'
import Sidebar from './components/Sidebar.jsx'
import Login from './pages/Login.jsx'
import Register from './pages/Register.jsx'
import Dashboard from './pages/Dashboard.jsx'
import CommandCenter from './pages/CommandCenter.jsx'
import Tasks from './pages/Tasks.jsx'
import TaskDetail from './pages/TaskDetail.jsx'
import Agents from './pages/Agents.jsx'
import Files from './pages/Files.jsx'
import { auth } from './api.js'

function ProtectedRoute() {
  const location = useLocation()
  if (!auth.isLoggedIn()) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }
  return <Outlet />
}

function Layout() {
  return (
    <div className="flex min-h-screen bg-navy-900 text-slate-100">
      <Sidebar />
      <main className="flex-1 ml-64 p-6 overflow-x-hidden">
        <Outlet />
      </main>
    </div>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/command" element={<CommandCenter />} />
          <Route path="/tasks" element={<Tasks />} />
          <Route path="/tasks/:id" element={<TaskDetail />} />
          <Route path="/agents" element={<Agents />} />
          <Route path="/files" element={<Files />} />
        </Route>
      </Route>
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}
