import { Sidebar } from './Sidebar.jsx'
import { Topbar } from './Topbar.jsx'

export function AppShell({
  page,
  batchCount,
  memoryStatus,
  mobileNav,
  setMobileNav,
  onNavigate,
  children,
}) {
  return (
    <div className="app-shell">
      <Sidebar
        page={page}
        batchCount={batchCount}
        memoryStatus={memoryStatus}
        mobileNav={mobileNav}
        onCloseMobile={() => setMobileNav(false)}
        onNavigate={onNavigate}
      />
      {mobileNav && (
        <button className="nav-scrim" onClick={() => setMobileNav(false)} aria-label="Close menu" />
      )}
      <main className="main-area">
        <Topbar page={page} onOpenMobile={() => setMobileNav(true)} />
        <div className="page-content page-transition" key={page}>
          {children}
        </div>
      </main>
    </div>
  )
}
