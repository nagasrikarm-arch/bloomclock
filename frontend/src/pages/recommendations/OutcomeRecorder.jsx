import { useState } from 'react'
import { ArrowRight } from 'lucide-react'
import { PanelTitle } from '../../components/common/PanelTitle.jsx'
import { Field } from '../../components/common/FormFields.jsx'
import { fetchEventRecommendations, recordEventOutcome } from '../../services/bloomclockApi.js'
import { dateLabel, getLocalToday } from '../../utils/dates.js'
import { BLOOM_STAGES } from '../../utils/stages.js'

export function OutcomeRecorder({ events, batches, setRecommendations, onRefresh }) {
  const [form, setForm] = useState({
    event_id: '',
    batch_id: '',
    actual_stage: 'Event-ready',
    recorded_on: getLocalToday(),
    stems_used: 0,
    notes: '',
  })
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [savedEvent, setSavedEvent] = useState('')
  const [savedOutcome, setSavedOutcome] = useState('')
  const [memoryConfirmed, setMemoryConfirmed] = useState(false)
  const event = events.find((item) => String(item.id) === String(form.event_id))
  const eligibleBatches = batches.filter(
    (batch) => !event?.flower_name || batch.flower.toLowerCase() === event.flower_name.toLowerCase(),
  )

  async function submit(e) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    setMessage('')
    setSavedEvent('')
    setSavedOutcome('')
    setMemoryConfirmed(false)
    try {
      const payload = {
        batch_id: form.batch_id ? Number(form.batch_id) : null,
        actual_stage: form.actual_stage,
        recorded_on: form.recorded_on,
        stems_used: Number(form.stems_used),
        notes: form.notes,
      }
      const result = await recordEventOutcome(form.event_id, payload)
      const batch = batches.find((item) => String(item.id) === String(form.batch_id))
      const outcomeSummary = `${form.actual_stage} on ${dateLabel(form.recorded_on)}${
        batch ? ` · Batch #${batch.id} (${batch.flower})` : ''
      }`
      setSavedEvent(form.event_id)
      setSavedOutcome(outcomeSummary)
      setMemoryConfirmed(result.stored_in_hindsight)
      await onRefresh()
      let recommendationRefreshError = ''
      try {
        const updatedRecommendations = await fetchEventRecommendations(form.event_id)
        setRecommendations((current) => ({ ...current, [form.event_id]: updatedRecommendations }))
      } catch (refreshError) {
        recommendationRefreshError = ` Recommendations could not refresh: ${refreshError.message}`
      }
      if (result.stored_in_hindsight) {
        setMessage(
          `Outcome recorded: ${outcomeSummary}. Hindsight confirmed retention.${recommendationRefreshError}`,
        )
      } else {
        setMessage(
          `Outcome recorded: ${outcomeSummary}. Hindsight did not confirm retention: ${
            result.memory_error || result.memory_status
          }.${recommendationRefreshError}`,
        )
      }
      setForm({ event_id: '', batch_id: '', actual_stage: 'Event-ready', recorded_on: getLocalToday(), stems_used: 0, notes: '' })
    } catch (err) {
      setMessage(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="panel outcome-entry-panel">
      <PanelTitle eyebrow="OUTCOME ANALYSIS · RETAIN" title="Record an observed outcome" />
      <p className="muted-copy">
        Store the observed stage and result in SQLite. When Hindsight confirms retention, the narrative can provide context for future analysis; it does not train a model.
      </p>
      {savedEvent && (
        <div className="learning-banner" role="status">
          <strong>{memoryConfirmed ? 'Experience Retained' : 'Outcome Recorded'}</strong>
          <span>
            {savedOutcome}.{' '}
            {memoryConfirmed
              ? 'Hindsight confirmed retention. This adds experiential context, not model training.'
              : 'Hindsight did not confirm retention; the SQLite outcome remains stored, but may not inform future retrieval.'}
          </span>
          <button
            type="button"
            className="button button-quiet"
            onClick={async () => {
              try {
                const result = await fetchEventRecommendations(savedEvent)
                setRecommendations((current) => ({ ...current, [savedEvent]: result }))
                setMessage('The same target scenario was rerun with the newly recorded outcome.')
              } catch (e) {
                setMessage(e.message)
              }
            }}
          >
            Rerun this comparison
          </button>
        </div>
      )}
      <form className="form-grid" onSubmit={submit}>
        <fieldset disabled={busy} className="outcome-fields">
          <Field label="Target scenario">
            <select
              required
              value={form.event_id}
              onChange={(e) => setForm({ ...form, event_id: e.target.value, batch_id: '' })}
            >
              <option value="">Choose the target scenario…</option>
              {events.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name} · {dateLabel(item.event_date)}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Batch record evaluated">
            <select
              value={form.batch_id}
              onChange={(e) => {
                const batch = batches.find((item) => String(item.id) === e.target.value)
                setForm({
                  ...form,
                  batch_id: e.target.value,
                  stems_used: batch
                    ? Math.min(Number(form.stems_used) || batch.quantity, batch.quantity)
                    : 0,
                })
              }}
            >
              <option value="">No specific batch</option>
              {eligibleBatches.map((batch) => (
                <option key={batch.id} value={batch.id}>
                  Batch #{batch.id} · {batch.flower} · {batch.quantity} stems
                </option>
              ))}
            </select>
          </Field>
        <Field label="Actual bloom stage">
          <select
            value={form.actual_stage}
            onChange={(e) => setForm({ ...form, actual_stage: e.target.value })}
          >
            {BLOOM_STAGES.map((stage) => (
              <option key={stage}>{stage}</option>
            ))}
          </select>
        </Field>
        <Field label="Outcome recorded on">
          <input
            required
            type="date"
            value={form.recorded_on}
            onChange={(e) => setForm({ ...form, recorded_on: e.target.value })}
          />
        </Field>
        <Field label="Units used (stems)">
          <input
            type="number"
            required
            min="0"
            max={
              form.batch_id
                ? batches.find((item) => String(item.id) === String(form.batch_id))?.quantity
                : 100000
            }
            value={form.stems_used}
            onChange={(e) => setForm({ ...form, stems_used: e.target.value })}
          />
        </Field>
        <Field label="Outcome analysis notes">
          <input
            value={form.notes}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
            placeholder="Record the observed stage or relevant conditions"
          />
        </Field>
        </fieldset>
        {message && (
          <div className="form-message field-wide" role="status">
            {message}
          </div>
        )}
        <button className="button button-primary form-submit" disabled={busy || !form.event_id}>
          {busy ? 'Recording outcome…' : 'Record observed outcome'}{' '}
          <ArrowRight size={15} />
        </button>
      </form>
    </section>
  )
}
