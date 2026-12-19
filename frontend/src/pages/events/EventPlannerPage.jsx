import { useState } from 'react'
import { ArrowRight } from 'lucide-react'
import { PageHeading } from '../../components/layout/PageHeading.jsx'
import { PanelTitle } from '../../components/common/PanelTitle.jsx'
import { DemoTag, LoadState } from '../../components/common/Feedback.jsx'
import { Field } from '../../components/common/FormFields.jsx'
import { createEvent } from '../../services/bloomclockApi.js'
import { dateLabel, daysUntil, getLocalToday } from '../../utils/dates.js'
import { BLOOM_STAGES } from '../../utils/stages.js'

export function EventPlannerPage({ events, loading, error, onRefresh }) {
  const [form, setForm] = useState({
    name: '',
    event_date: getLocalToday(),
    flower_name: '',
    stem_count: 1,
    desired_stage: 'Event-ready',
  })
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  async function submit(e) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    setMessage('')
    try {
      const result = await createEvent({ ...form, stem_count: Number(form.stem_count) })
      setMessage(`Target scenario saved. Memory status: ${result.memory_status}.`)
      setForm({ ...form, name: '', flower_name: '' })
      await onRefresh()
    } catch (err) {
      setMessage(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <PageHeading
        eyebrow="OPERATIONAL FORECASTING WORKSPACE"
        title="Target Scenario Analysis"
        description="Configure target conditions to evaluate batch readiness against a required bloom stage and date."
      />
      <div className="event-layout">
        <section className="panel event-form-panel">
          <PanelTitle eyebrow="FORECAST PARAMETERS · READINESS CONSTRAINTS" title="Configure target scenario" />
          <form className="form-grid" onSubmit={submit}>
            <Field label="Scenario name" wide>
              <input
                required
                minLength="2"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g. January bloom-readiness target"
              />
            </Field>
            <Field label="Target date">
              <input
                required
                type="date"
                value={form.event_date}
                onChange={(e) => setForm({ ...form, event_date: e.target.value })}
              />
            </Field>
            <Field label="Target variety">
              <input
                value={form.flower_name}
                onChange={(e) => setForm({ ...form, flower_name: e.target.value })}
                placeholder="e.g. Peony"
              />
            </Field>
            <Field label="Required batch quantity (stems)">
              <input
                required
                type="number"
                min="1"
                value={form.stem_count}
                onChange={(e) => setForm({ ...form, stem_count: e.target.value })}
              />
            </Field>
            <Field label="Required bloom stage">
              <select
                value={form.desired_stage}
                onChange={(e) => setForm({ ...form, desired_stage: e.target.value })}
              >
                {BLOOM_STAGES.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </Field>
            {message && (
              <div className="form-message" role="status">
                {message}
              </div>
            )}
            <button className="button button-primary full-width form-submit" disabled={busy}>
              {busy ? 'Saving scenario…' : 'Save target scenario'} <ArrowRight size={16} />
            </button>
          </form>
        </section>
        <section className="panel">
          <PanelTitle eyebrow="CONFIGURED FORECAST PARAMETERS" title="Saved target scenarios" />
          <LoadState
            loading={loading}
            error={error}
            onRetry={onRefresh}
            empty={events.length === 0 ? 'Saved target scenarios will appear here.' : null}
          />
          {!loading && !error && (
            <div className="planned-events">
              {events
                .slice()
                .sort((a, b) => a.event_date.localeCompare(b.event_date))
                .map((e) => (
                  <article className="planned-event" key={e.id}>
                    <div className="event-date-block">
                      <strong>{dateLabel(e.event_date, { day: '2-digit' })}</strong>
                      <span>{dateLabel(e.event_date, { month: 'short' }).toUpperCase()}</span>
                    </div>
                    <div className="planned-event-copy">
                      <strong>
                        {e.name}
                        {e.is_synthetic && <DemoTag />}
                      </strong>
                      <span>
                        {e.flower_name || 'Any variety'} · {e.stem_count} stems
                      </span>
                      <small>
                        {e.desired_stage} desired · {daysUntil(e.event_date)}
                      </small>
                    </div>
                  </article>
                ))}
            </div>
          )}
        </section>
      </div>
    </>
  )
}
