import { Route, Routes } from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { ComingSoonPage } from './pages/ComingSoonPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { OverviewPage } from './pages/OverviewPage'
import { PlanHistoryPage } from './pages/PlanHistoryPage'
import { ProjectDetailPage } from './pages/ProjectDetailPage'
import { ProjectsPage } from './pages/ProjectsPage'
import { TasksPage } from './pages/TasksPage'
import { TodayPage } from './pages/TodayPage'

function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<TodayPage />} />
        <Route path="overview" element={<OverviewPage />} />
        <Route path="plan/:date" element={<PlanHistoryPage />} />
        <Route path="projects" element={<ProjectsPage />} />
        <Route path="projects/:projectId" element={<ProjectDetailPage />} />
        <Route path="tasks" element={<TasksPage />} />
        <Route path="focus" element={<ComingSoonPage section="Focus" />} />
        <Route path="reflect" element={<ComingSoonPage section="Reflect" />} />
        <Route path="inbox" element={<ComingSoonPage section="Inbox" />} />
        <Route
          path="calendar"
          element={<ComingSoonPage section="Calendar" />}
        />
        <Route path="settings" element={<ComingSoonPage section="Settings" />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

export default App
