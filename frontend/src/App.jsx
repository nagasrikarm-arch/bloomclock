import { useState } from 'react'
import { useBloomClockData } from './hooks/useBloomClockData.js'
import { AppShell } from './components/layout/AppShell.jsx'
import { DashboardPage } from './pages/dashboard/DashboardPage.jsx'
import { InventoryPage } from './pages/inventory/InventoryPage.jsx'
import { EventPlannerPage } from './pages/events/EventPlannerPage.jsx'
import { RecommendationsPage } from './pages/recommendations/RecommendationsPage.jsx'
import { MemoryCentrePage } from './pages/memory/MemoryCentrePage.jsx'

function App() {
  const [page, setPage] = useState('Dashboard')
  const [activeBatch, setActiveBatch] = useState(null)
  const [mobileNav, setMobileNav] = useState(false)
  const {
    batches,
    events,
    memoryStatus,
    memoryActivity,
    memoryActivityError,
    loading,
    error,
    recommendations,
    setRecommendations,
    reload,
  } = useBloomClockData()

  const navigate = (next, batch = null) => {
    setPage(next)
    setActiveBatch(batch)
    setMobileNav(false)
  }

  const refreshPage = async () => {
    await reload()
  }

  const shellProps = {
    batches,
    events,
    memoryStatus,
    memoryActivity,
    memoryActivityError,
    loading,
    error,
    onRefresh: refreshPage,
    onNavigate: navigate,
    activeBatch,
    recommendations,
    setRecommendations,
  }

  return (
    <AppShell
      page={page}
      batchCount={batches.length}
      memoryStatus={memoryStatus}
      mobileNav={mobileNav}
      setMobileNav={setMobileNav}
      onNavigate={navigate}
    >
      {page === 'Dashboard' && <DashboardPage {...shellProps} />}
      {page === 'Batch Inventory' && <InventoryPage {...shellProps} />}
      {page === 'Event Planner' && <EventPlannerPage {...shellProps} />}
      {page === 'Recommendations' && <RecommendationsPage {...shellProps} />}
      {page === 'Memory Centre' && <MemoryCentrePage {...shellProps} />}
    </AppShell>
  )
}

export default App
