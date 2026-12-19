import { useState } from 'react'
import { ArrowRight, Pencil } from 'lucide-react'
import { Modal } from '../../components/common/Modal.jsx'
import { Field } from '../../components/common/FormFields.jsx'
import { Notice } from '../../components/common/Feedback.jsx'
import { createBatchObservation } from '../../services/bloomclockApi.js'
import { dateLabel, getLocalToday } from '../../utils/dates.js'
import { BLOOM_STAGES } from '../../utils/stages.js'

export function BatchDetailModal({
  detail,
  message: detailMessage,
  onDismissMessage,
  onClose,
  onRefresh,
  onEdit,
}) {
  const { batch, observations, outcomes } = detail
  const [form, setForm] = useState({
    observed_on: getLocalToday(),
    bloom_stage: batch.latest_observed_stage || batch.current_stage,
    notes: '',
  })
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')

  async function save(e) {
    e.preventDefault()
    if (saving) return
    setSaving(true)
    try {
      const result = await createBatchObservation(batch.id, form)
      setMessage(
        result.memory_saved
          ? 'Observation saved; Hindsight confirmed retention.'
          : result.memory_status === 'skipped'
            ? 'Observation saved; no memory retention was needed for this unchanged observation.'
            : `Observation saved. Hindsight status: ${result.memory_status}.`,
      )
      await onRefresh()
    } catch (err) {
      setMessage(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal title={`${batch.flower} · Batch #${batch.id}`} onClose={onClose} wide>
      <button
        type="button"
        className="button button-quiet"
        onClick={() => onEdit(batch)}
      >
        <Pencil size={15} /> Edit batch details
      </button>
      {detailMessage && <Notice text={detailMessage} onClose={onDismissMessage} />}
      <div className="detail-summary">
        <div>
          <span>SPECIES / VARIETY</span>
          <strong>{batch.flower}</strong>
        </div>
        <div>
          <span>CULTIVAR CLASSIFICATION</span>
          <strong>{batch.cultivar || 'Not specified'}</strong>
        </div>
        <div>
          <span>ARRIVAL DATE</span>
          <strong>{dateLabel(batch.received_date)}</strong>
        </div>
        <div>
          <span>BATCH QUANTITY</span>
          <strong>{batch.quantity} stems</strong>
        </div>
        <div>
          <span>SOURCE ORGANIZATION</span>
          <strong>{batch.supplier || 'Not listed'}</strong>
        </div>
        <div>
          <span>LATEST OBSERVED STAGE</span>
          <strong>{batch.latest_observed_stage || batch.current_stage}</strong>
        </div>
      </div>
      <div className="detail-columns">
        <div>
          <h3 className="subheading">Observation timeline</h3>
          {observations.length ? (
            <div className="observation-list">
              {observations.map((o, i) => (
                <div className="observation-row" key={o.id || i}>
                  <span className="observation-dot" />
                  <div>
                    <strong>{o.bloom_stage}</strong>
                    <small>
                      {dateLabel(o.observed_on)}
                      {o.notes ? ` · ${o.notes}` : ''}
                    </small>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="muted-copy">No lifecycle observations recorded yet.</div>
          )}
          <h3 className="subheading outcome-heading">Recorded outcomes</h3>
          {outcomes.length ? (
            outcomes.map((o) => (
              <div className="outcome-card" key={o.id}>
                <strong>{o.actual_stage}</strong>
                <span>
                  {dateLabel(o.recorded_on)} · {o.stems_used} stems used
                </span>
                {o.notes && <p>{o.notes}</p>}
              </div>
            ))
          ) : (
            <div className="muted-copy">No recorded outcome is linked to this batch.</div>
          )}
        </div>
        <form className="observation-form" onSubmit={save}>
          <h3 className="subheading">RETAIN a batch observation</h3>
          {message && <Notice text={message} onClose={() => setMessage('')} />}
          <Field label="Observed on">
            <input
              type="date"
              required
              value={form.observed_on}
              onChange={(e) => setForm({ ...form, observed_on: e.target.value })}
            />
          </Field>
          <Field label="Bloom stage">
            <select
              value={form.bloom_stage}
              onChange={(e) => setForm({ ...form, bloom_stage: e.target.value })}
            >
              {BLOOM_STAGES.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </Field>
          <Field label="Notes">
            <textarea
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              placeholder="Record a lifecycle change or environmental condition"
            />
          </Field>
          <button className="button button-primary full-width" disabled={saving}>
            {saving ? 'Retaining…' : 'Retain observation'} <ArrowRight size={15} />
          </button>
        </form>
      </div>
    </Modal>
  )
}
