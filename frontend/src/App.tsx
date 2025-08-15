/**
 * Main App Component for JobGenie Frontend.
 * 
 * Handles routing, authentication flow, protected routes, theme management,
 * and global state initialization.
 */

import { Routes, Route } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'

import { useEnvironment } from './hooks/useEnvironment'
import Dashboard from './pages/Dashboard'
import Login from './pages/Login'
import NotFound from './pages/NotFound'

function App() {
  const { appName, debug } = useEnvironment()

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Toast notifications */}
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 4000,
          style: {
            background: '#363636',
            color: '#fff',
          },
        }}
      />

      {/* Debug indicator */}
      {debug && (
        <div className="fixed bottom-4 right-4 z-50 rounded-md bg-yellow-500 px-2 py-1 text-xs font-medium text-black">
          DEBUG MODE
        </div>
      )}

      {/* Main application routes */}
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/login" element={<Login />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </div>
  )
}

export default App 