import { Flower2, RefreshCw, X } from 'lucide-react'

export function DemoTag() {
  return <span className="demo-tag" title="Synthetic dataset record">SYNTHETIC</span>
}

export function LoadState({ loading, error, empty, onRetry }) {
  if (loading) {
    return (
      <div className="state-box">
        <span className="spinner" />
        Loading BloomClock data…
      </div>
    )
  }
  if (error) {
    return (
      <div className="state-box error-state">
        <strong>We couldn’t load this view</strong>
        <span>{error}</span>
        <button className="button button-quiet" onClick={onRetry}>
          <RefreshCw size={15} /> Try again
        </button>
      </div>
    )
  }
  if (empty) {
    return (
      <div className="state-box">
        <span className="empty-flower">
          <Flower2 size={25} />
        </span>
        {empty}
      </div>
    )
  }
  return null
}

export function EmptyInline({ title, copy, action }) {
  return (
    <div className="inline-empty">
      <span className="empty-flower">
        <Flower2 size={20} />
      </span>
      <strong>{title}</strong>
      <p>{copy}</p>
      {action}
    </div>
  )
}

export function Notice({ text, onClose }) {
  return (
    <div className="notice" role="status">
      {text}
      {onClose && (
        <button onClick={onClose} aria-label="Dismiss">
          <X size={15} />
        </button>
      )}
    </div>
  )
}
