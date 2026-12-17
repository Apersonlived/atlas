import { Outlet } from 'react-router-dom'
import { FloatingTimer } from './FloatingTimer'
import { Sidebar } from './Sidebar'
import { FocusProvider } from '../focus/FocusProvider'

export function AppShell() {
  return (
    <FocusProvider>
      <div className="shell">
        <Sidebar />
        <main className="main">
          <Outlet />
        </main>
        <FloatingTimer />
      </div>
    </FocusProvider>
  )
}
