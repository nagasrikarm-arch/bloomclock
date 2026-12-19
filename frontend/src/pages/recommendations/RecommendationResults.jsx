import { useState } from 'react'
import { RefreshCw } from 'lucide-react'
import { PageHeading } from '../../components/layout/PageHeading.jsx'
import { EmptyInline, Notice } from '../../components/common/Feedback.jsx'
import { Field } from '../../components/common/FormFields.jsx'
import { fetchEventRecommendations } from '../../services/bloomclockApi.js'
import { dateLabel } from '../../utils/dates.js'
import { RecommendationCard } from './RecommendationCard.jsx'
import { getStageMeta } from '../../utils/stages.js'
import { DemoTag } from '../../components/common/Feedback.jsx'

export function RecommendationResults({
  events,
  batches,
  recommendations,
  setRecommendations,
}) {
  const [eventId, setEventId] = useState('')
  const [busy, setBusy] = useState(false)
  const [approve, setApprove] = useState({})
  const [message, setMessage] = useState('')
  const [memoryOn, setMemoryOn] = useState(true)
  const [offline, setOffline] = useState(false)
  const data = recommendations[eventId]

  async function load(id, useMemory = memoryOn) {
    setEventId(id)
    if (!id) return
    setBusy(true)
    setMessage('')
    setOffline(false)
    setRecommendations((old) => {
      const next = { ...old }
      delete next[id]
      return next
    })
    try {
      if (!useMemory) {
        const event = events.find((item) => String(item.id) === String(id))
        const stage = (batch) => batch.latest_observed_stage || batch.current_stage
        const excluded = batches.flatMap((batch) => {
          const reasons = []
          if (
            event?.flower_name &&
            batch.flower?.toLowerCase() !== event.flower_name.toLowerCase()
          ) {
            reasons.push('Variety does not match the target scenario.')
          }
          if (Number(batch.quantity) < Number(event?.stem_count || 1)) {
            reasons.push(`Insufficient quantity: ${batch.quantity} available.`)
          }
          return reasons.length ? [{ batch_id: batch.id, reasons }] : []
        })
        const candidates = batches.filter((batch) =>
          (!event?.flower_name || batch.flower?.toLowerCase() === event.flower_name.toLowerCase()) &&
          Number(batch.quantity) >= Number(event?.stem_count || 1)
        ).map((batch) => ({
          batch_id: batch.id,
          compatibility_score: Math.max(0, 100 - Math.abs(getStageMeta(stage(batch)).progress - getStageMeta(event?.desired_stage).progress)),
          reason: `Stage fit only: current stage is ${stage(batch)}; target is ${event?.desired_stage}. No historical experience was used.`,
          historical_supporting_batch_ids: [],
          matching_factors: [{ name: 'Current stage fit', score_points: Math.max(0, 100 - Math.abs(getStageMeta(stage(batch)).progress - getStageMeta(event?.desired_stage).progress)), explanation: 'Compared current stage with the target scenario.' }],
        })).sort((a, b) => b.compatibility_score - a.compatibility_score)
        setRecommendations((old) => ({ ...old, [id]: { event, recommendations: candidates, excluded_batches: excluded, historical_evidence: [], historical_evidence_status: 'No historical experience used', memory_status: 'off', limitations: ['Stage fit only. No historical experience was used.'] } }))
        return
      }
      const result = await fetchEventRecommendations(id)
      setRecommendations((old) => ({ ...old, [id]: result }))
      setOffline(result.memory_status !== 'connected')
    } catch (e) {
      setMessage(e.message)
      setOffline(useMemory)
    } finally {
      setBusy(false)
    }
  }

  function approveBatch(rec) {
    const key = `${eventId}:${rec.batch_id}`
    setApprove({ ...approve, [key]: true })
    setMessage(
      `Candidate marked for review for this session: Batch #${rec.batch_id}. Check the stage and quantity before use.`,
    )
  }

  const evidenceInsufficient =
    memoryOn &&
    (String(data?.historical_evidence_status || '')
      .toLowerCase()
      .includes('insufficient historical evidence') ||
      (data?.limitations || []).some((item) =>
        item.toLowerCase().includes('insufficient historical evidence'),
      ))

  return (
    <>
      <PageHeading
        eyebrow="HISTORICAL PATTERN RETRIEVAL · BATCH COMPARISON"
        title="Predictive Bloom Intelligence"
        description="Rank batches by current-stage fit and retrieved outcomes. Compatibility points are not confidence scores or time-to-stage forecasts."
      />
      <section className="panel recommendation-panel">
        <div className="selector-row">
          <Field label="Select target scenario">
            <select value={eventId} onChange={(e) => load(e.target.value)}>
              <option value="">Select a target scenario…</option>
              {events.map((e) => (
                <option key={e.id} value={e.id}>
                  {e.name} · {dateLabel(e.event_date)}
                </option>
              ))}
            </select>
          </Field>
          <button
            className="button button-quiet"
            onClick={() => eventId && load(eventId)}
            disabled={!eventId || busy}
          >
            <RefreshCw size={15} /> Refresh
          </button>
        </div>
        {message && <Notice text={message} onClose={() => setMessage('')} />}
        {eventId && (
          <>
            <div className="memory-strip">
              <strong>Experiential memory</strong>
              <button
                className={`button ${memoryOn ? 'button-primary' : 'button-quiet'}`}
                aria-pressed={memoryOn}
                disabled={busy}
                onClick={() => {
                  const next = !memoryOn
                  setMemoryOn(next)
                  load(eventId, next)
                }}
              >
                Memory {memoryOn ? 'ON' : 'OFF'}
              </button>
              <span>
                {memoryOn
                  ? 'Retrieve comparable historical experiences when the memory service is available.'
                  : 'Historical experiences are not used; results use structured batch data only.'}
              </span>
            </div>
            {offline && memoryOn && (
              <div className="memory-offline-note" role="status">
                Hindsight is unavailable. Structured batch data remains accessible, but
                historical experience retrieval is temporarily unavailable.
              </div>
            )}
          </>
        )}
        {!eventId ? (
          <EmptyInline
            title="Select a target scenario to begin"
            copy="Retrieve comparable experiences and evaluate batch records against the target date, bloom stage, and quantity."
          />
        ) : busy ? (
          <div className="state-box">
            <span className="spinner" />
            Retrieving historical patterns and comparing candidate batches…
          </div>
        ) : (
          data && (
            <>
              <div className="recommendation-context">
                <div>
                  <span>TARGET SCENARIO</span>
                  <strong>{data.event.name}</strong>
                </div>
                <div>
                  <span>TARGET VARIETY</span>
                  <strong>{data.event.flower_name || 'Any variety'}</strong>
                </div>
                <div>
                  <span>TARGET DATE</span>
                  <strong>{dateLabel(data.event.event_date)}</strong>
                </div>
                <div>
                  <span>REQUIRED</span>
                  <strong>
                    {data.event.stem_count} stems · {data.event.desired_stage}
                  </strong>
                </div>
              </div>
              <div className="memory-connection">
                <span
                  className={`connection-indicator ${
                    data.memory_status === 'connected' ? 'connected' : ''
                  }`}
                />
                <div>
                  <strong>
                    {memoryOn
                      ? `Hindsight status: ${data.memory_status}`
                        : 'No historical experience used'}
                  </strong>
                  <span>
                    {data.memory_error ||
                      data.historical_evidence_status ||
                      'Results rank stage fit and, when supported, retrieved historical outcomes.'}
                  </span>
                </div>
              </div>
              <section className="prediction-results">
                <h2 className="subheading">Evidence-Based Batch Comparison</h2>
                <h3 className="prediction-section-title">Allocation Candidates</h3>
                <div className="recommendation-list">
                  {data.recommendations?.length ? (
                    data.recommendations.map((rec) => (
                      <RecommendationCard
                        key={rec.batch_id}
                        rec={rec}
                        batch={batches.find((item) => item.id === rec.batch_id)}
                        approved={Boolean(approve[`${eventId}:${rec.batch_id}`])}
                        onApprove={approveBatch}
                        evidence={data.historical_evidence || []}
                        synthetic={Boolean(
                          batches.find((item) => item.id === rec.batch_id)?.is_synthetic,
                        )}
                        memoryOn={memoryOn}
                      />
                    ))
                  ) : (
                    <EmptyInline
                      title="No matching batches found"
                      copy={data.status || 'No candidates meet the target scenario requirements.'}
                    />
                  )}
                </div>
                <section className="excluded-batches">
                  <h3 className="prediction-section-title">Batch Eligibility</h3>
                  {data.excluded_batches?.length ? (
                    data.excluded_batches.map((item) => (
                      <p key={item.batch_id}>
                        Batch #{item.batch_id}: {(item.reasons || []).join(' ')}
                      </p>
                    ))
                  ) : (
                    <p>No candidates were excluded by the current matching criteria.</p>
                  )}
                </section>
                <section className="evidence-box">
                  <div className="evidence-heading">
                    <h3>Supporting Historical Outcomes</h3>
                    <span>{data.historical_evidence?.length || 0} records retrieved</span>
                  </div>
                  {data.historical_evidence?.length ? (
                    data.historical_evidence.map((item, i) => (
                      <blockquote key={i}>
                        <p>{item.text}</p>
                        <small>
                          {item.source} ·{' '}
                          {item.batch_ids?.length
                            ? `Batch ${item.batch_ids.map((id) => `#${id}`).join(', ')}`
                            : 'Batch not identified'}
                          {item.is_synthetic && <DemoTag />}
                        </small>
                      </blockquote>
                    ))
                  ) : (
                    <p className="evidence-empty">
                      {memoryOn
                        ? 'No historical evidence was returned for this comparison.'
                        : 'Historical experiences were not used for this comparison.'}
                    </p>
                  )}
                </section>
                <section className="limitations-box evidence-sufficiency">
                  <strong>Evidence Sufficiency</strong>
                  {evidenceInsufficient && (
                    <p className="insufficient-evidence">
                      Insufficient historical evidence. Additional recorded outcomes are needed
                      before historical evidence can affect this comparison.
                    </p>
                  )}
                  {!memoryOn && (
                    <p>
                      No historical experiences were used; this result is not a memory-based
                      prediction.
                    </p>
                  )}
                  <p>
                    {memoryOn
                      ? data.historical_evidence_status ||
                        'The backend did not provide a separate evidence sufficiency assessment.'
                      : 'Evidence sufficiency is not assessed without historical experience retrieval.'}
                  </p>
                  {!!data.limitations?.length && (
                    <ul>
                      {data.limitations.map((item, i) => (
                        <li key={i}>{item}</li>
                      ))}
                    </ul>
                  )}
                </section>
              </section>
            </>
          )
        )}
      </section>
    </>
  )
}
