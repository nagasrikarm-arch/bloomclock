import { useEffect, useState } from 'react'
import { Flower2 } from 'lucide-react'
import { DemoTag, EmptyInline } from '../../components/common/Feedback.jsx'
import { fetchBatchOutcomes } from '../../services/bloomclockApi.js'
import { dateLabel } from '../../utils/dates.js'

export function OutcomesList({ batches, loading, onError }) {
  const [outcomes, setOutcomes] = useState([])
  const [outcomeLoading, setOutcomeLoading] = useState(true)
  const [outcomeError, setOutcomeError] = useState('')

  useEffect(() => {
    let live = true
    setOutcomeError('')
    if (batches.length === 0) {
      setOutcomes([])
      setOutcomeLoading(false)
      return () => {
        live = false
      }
    }
    setOutcomeLoading(true)
    Promise.all(
      batches.map(async (b) =>
        (await fetchBatchOutcomes(b.id)).map((r) => ({
          ...r,
          flower: b.flower,
          batch_synthetic: b.is_synthetic,
        })),
      ),
    )
      .then((rows) => {
        if (live) {
          setOutcomes(rows.flat().sort((a, b) => b.recorded_on.localeCompare(a.recorded_on)))
        }
      })
      .catch((e) => {
        if (live) {
          setOutcomeError(e.message)
          onError?.(e.message)
        }
      })
      .finally(() => {
        if (live) setOutcomeLoading(false)
      })
    return () => {
      live = false
    }
  }, [batches, onError])

  if (loading || outcomeLoading) {
    return (
      <div className="state-box">
        <span className="spinner" />
        Loading outcomes…
      </div>
    )
  }
  if (outcomeError) {
    return (
      <div className="state-box error-state">
        <strong>Historical outcomes could not be loaded</strong>
        <span>{outcomeError}</span>
      </div>
    )
  }
  return (
    <>
      <div className="outcome-count">
        {outcomes.length} recorded {outcomes.length === 1 ? 'outcome' : 'outcomes'} linked to
        listed SQLite batch records
      </div>
      {outcomes.length ? (
        <div className="outcome-list">
          {outcomes.map((o) => (
            <article className="outcome-row" key={o.id}>
              <span className="outcome-flower">
                <Flower2 size={16} />
              </span>
              <div>
                <strong>
                  {o.flower} · {o.actual_stage}
                  {o.batch_synthetic && <DemoTag />}
                </strong>
                <small>
                  Batch #{o.batch_id || '—'} · {dateLabel(o.recorded_on)} · {o.stems_used} stems used
                </small>
                {o.notes && <p>{o.notes}</p>}
              </div>
            </article>
          ))}
        </div>
      ) : (
        <EmptyInline
          title="No historical outcomes recorded"
          copy="Outcomes remain structured SQLite records; narratives can inform future retrieval only after Hindsight confirms retention."
        />
      )}
    </>
  )
}
