export function BloomMark({ size = 22 }) {
  return <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true"><g fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round"><path d="M16 16c-8-2-8-9-2-9 2 0 3 2 2 9Zm0 0c2-8 9-8 9-2 0 2-2 3-9 2Zm0 0c8 2 8 9 2 9-2 0-3-2-2-9Zm0 0c-2 8-9 8-9 2 0-2 2-3 9-2Z"/><circle cx="16" cy="16" r="2.2"/><path d="M16 18v9m0-4c-3-3-5-2-6-1"/></g></svg>
}

export function SprigDivider() {
  return <svg className="sprig-divider" viewBox="0 0 160 24" aria-hidden="true"><path d="M4 18c38-15 84-15 152-5M44 11c-1-6-6-8-11-7 1 5 5 8 11 7Zm32-4c1-5 6-7 10-6-1 5-5 7-10 6Zm31 0c1-5 6-6 10-5-1 4-5 6-10 5Z" fill="none" stroke="currentColor" strokeWidth="1" strokeLinecap="round"/></svg>
}

export function StageIcon({ stage = 'Bud', size = 18 }) {
  const level = /ready|full|bloom/i.test(stage) ? 3 : /half|opening|open/i.test(stage) ? 2 : 1
  return <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"><path d="M12 21v-8m0 4c-4-4-7-2-8 0 4 2 6 2 8 0Zm0-5c-2-5 0-8 3-9 2 4 1 7-3 9Z"/>{level > 1 && <path d="M12 12c-5-1-7-4-6-7 4 0 7 3 6 7Z"/>}{level > 2 && <circle cx="12" cy="7" r="3"/>}</svg>
}
