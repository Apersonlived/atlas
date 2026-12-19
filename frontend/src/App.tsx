import { Route, Routes } from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { RequireAuth } from './components/RequireAuth'
import { FocusProvider } from './focus/FocusProvider'
import { AccountPage } from './pages/AccountPage'
import { CalendarPage } from './pages/CalendarPage'
import { FocusOverlayPage } from './pages/FocusOverlayPage'
import { FocusPage } from './pages/FocusPage'
import { InboxPage } from './pages/InboxPage'
import { LoginPage } from './pages/LoginPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { OverviewPage } from './pages/OverviewPage'
import { PlanHistoryPage } from './pages/PlanHistoryPage'
import { ProjectDetailPage } from './pages/ProjectDetailPage'
import { ProjectsPage } from './pages/ProjectsPage'
import { ReflectPage } from './pages/ReflectPage'
import { RegisterPage } from './pages/RegisterPage'
import { SettingsPage } from './pages/SettingsPage'
import { TasksPage } from './pages/TasksPage'
import { TodayPage } from './pages/TodayPage'

function App() {
  return (
    <Routes>
      <Route path="login" element={<LoginPage />} />
      <Route path="register" element={<RegisterPage />} />
      <Route element={<RequireAuth />}>
        <Route
          path="focus-overlay"
          element={
            <FocusProvider>
              <FocusOverlayPage />
            </FocusProvider>
          }
        />
        <Route element={<AppShell />}>
          <Route index element={<TodayPage />} />
          <Route path="overview" element={<OverviewPage />} />
          <Route path="plan/:date" element={<PlanHistoryPage />} />
          <Route path="projects" element={<ProjectsPage />} />
          <Route path="projects/:projectId" element={<ProjectDetailPage />} />
          <Route path="tasks" element={<TasksPage />} />
          <Route path="focus" element={<FocusPage />} />
          <Route path="reflect" element={<ReflectPage />} />
          <Route path="inbox" element={<InboxPage />} />
          <Route path="calendar" element={<CalendarPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="account" element={<AccountPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Route>
    </Routes>
  )
}

export default App
