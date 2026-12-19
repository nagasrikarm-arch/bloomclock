import { useEffect, useState } from 'react'
import { useBloomClockData } from './hooks/useBloomClockData.js'
import { AppShell } from './components/layout/AppShell.jsx'
import { DashboardPage } from './pages/dashboard/DashboardPage.jsx'
import { InventoryPage } from './pages/inventory/InventoryPage.jsx'
import { EventPlannerPage } from './pages/events/EventPlannerPage.jsx'
import { RecommendationsPage } from './pages/recommendations/RecommendationsPage.jsx'
import { MemoryCentrePage } from './pages/memory/MemoryCentrePage.jsx'
import { AuthPage } from './components/AuthPage.jsx'
import { api, setCsrfToken } from './services/api.js'

function App() {
  const [page, setPage] = useState('Dashboard')
  const [activeBatch, setActiveBatch] = useState(null)
  const [mobileNav, setMobileNav] = useState(false)
  const [user, setUser] = useState(null)
  const [authChecked, setAuthChecked] = useState(false)
  useEffect(() => {
    api('/auth/session').then(session => { setCsrfToken(session.csrf_token); setUser(session.user) })
      .catch(() => {}).finally(() => setAuthChecked(true))
  }, [])
  useEffect(() => {
    const expireSession = () => { setCsrfToken(''); setUser(null) }
    window.addEventListener('bloomclock:unauthorized', expireSession)
    return () => window.removeEventListener('bloomclock:unauthorized', expireSession)
  }, [])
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
  } = useBloomClockData(Boolean(user))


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
    user,
    onLogout: async () => { try { await api('/auth/logout', { method: 'POST' }) } finally { setCsrfToken(''); setUser(null) } },
  }

  if (!authChecked) return <main className="auth-page"><p>Opening your private workspace…</p></main>
  if (!user) return <AuthPage onAuthenticated={setUser} />
  return (
    <AppShell
      page={page}
      batchCount={batches.length}
      memoryStatus={memoryStatus}
      mobileNav={mobileNav}
      setMobileNav={setMobileNav}
      onNavigate={navigate}
      user={user}
      onLogout={shellProps.onLogout}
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
