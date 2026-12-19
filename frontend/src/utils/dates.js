export function getLocalToday() {
  const localNow = new Date()
  const year = localNow.getFullYear()
  const month = String(localNow.getMonth() + 1).padStart(2, '0')
  const day = String(localNow.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

export function dateLabel(value, options = { month: 'short', day: 'numeric', year: 'numeric' }) {
  return value ? new Date(`${value}T12:00:00`).toLocaleDateString(undefined, options) : '—'
}

export function daysUntil(date) {
  const today = getLocalToday()
  const diff = Math.ceil((new Date(`${date}T12:00:00`) - new Date(`${today}T12:00:00`)) / 86400000)
  return diff === 0 ? 'Today' : diff === 1 ? 'Tomorrow' : `${diff} days`
}
