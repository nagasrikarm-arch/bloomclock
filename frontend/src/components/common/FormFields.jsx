import { ArrowRight } from 'lucide-react'

export function Field({ label, children, wide }) {
  return (
    <label className={`field ${wide ? 'field-wide' : ''}`}>
      <span>{label}</span>
      {children}
    </label>
  )
}

export function FormButtons({ busy, onCancel, submit }) {
  return (
    <div className="form-actions field-wide">
      <button type="button" className="button button-quiet" onClick={onCancel}>
        Cancel
      </button>
      <button className="button button-primary" disabled={busy}>
        {busy ? 'Saving…' : submit} <ArrowRight size={15} />
      </button>
    </div>
  )
}
