import { Check } from 'lucide-react'
import { getStageMeta } from '../../utils/stages.js'
import { DemoTag } from '../../components/common/Feedback.jsx'

const RING_CIRCUMFERENCE = 2 * Math.PI * 28

export function RecommendationCard({ rec, batch, approved, onApprove, evidence = [], synthetic = false, memoryOn = true }) {
  const score = Number(rec.compatibility_score ?? rec.score ?? 0)
  const stageMeta = getStageMeta(batch?.latest_observed_stage || batch?.current_stage)
  const ringColor =
    stageMeta.tone === 'rose'
      ? 'var(--rose-quartz)'
      : stageMeta.tone === 'brass'
        ? 'var(--antique-brass)'
        : 'var(--botanical-green)'

  return (
    <article className="recommendation-card">
      <div className="recommendation-main">
        <div>
          <div className="recommendation-topline">
            <span className="match-label">ALLOCATION CANDIDATE {synthetic && <DemoTag />}</span>
            <span className={`stage-pill tone-${stageMeta.tone}`}>
              {batch?.latest_observed_stage || batch?.current_stage || 'Stage unavailable'}
            </span>
          </div>
          <h3>
            {batch?.flower || 'Variety unavailable'}{' '}
            {batch?.cultivar && <span>· {batch?.cultivar}</span>}
          </h3>
          <p>
            Batch #{rec.batch_id} · {batch?.quantity ?? 'Quantity unavailable'} stems available
          </p>
          <p className="recommendation-reason">{rec.reason}</p>
          <div className="supporting">
            <strong>Supporting historical outcomes</strong>
            <p>{!memoryOn ? 'No historical experience used. This result is based on current-stage fit only.' : (rec.historical_supporting_batch_ids || []).length >= 2 ? `${rec.historical_supporting_batch_ids.length} distinct comparable batches support this result.` : 'Insufficient historical evidence. Fewer than two distinct comparable batches support this result.'}</p>
            {(rec.historical_supporting_batch_ids || []).length > 0 && <ul>{rec.historical_supporting_batch_ids.map((id) => {
              const source = evidence.find((item) => (item.batch_ids || []).some((value) => String(value) === String(id)))
              return <li key={id}>Batch #{id}{source?.is_synthetic && <DemoTag />} — {source?.text || 'Observed outcome details unavailable.'}</li>
            })}</ul>}
          </div>
        </div>
        <div className="recommendation-score-col">
          <div
            className="score-ring-wrap"
            role="img"
            aria-label={`Compatibility score: ${Math.round(score)} points out of 100; not a probability or confidence estimate`}
          >
            <svg className="score-ring-svg" viewBox="0 0 64 64" aria-hidden="true">
              <circle cx="32" cy="32" r="28" fill="none" stroke="var(--surface-subtle)" strokeWidth="6" />
              <circle
                className="score-ring-fill"
                cx="32"
                cy="32"
                r="28"
                fill="none"
                stroke={ringColor}
                strokeWidth="6"
                strokeLinecap="round"
                strokeDasharray={RING_CIRCUMFERENCE}
                strokeDashoffset={
                  RING_CIRCUMFERENCE * (1 - Math.min(100, Math.max(0, score)) / 100)
                }
                transform="rotate(-90 32 32)"
              />
            </svg>
            <span className="score-ring-value">{Math.round(score)}</span>
          </div>
          <button
            className={`button ${approved ? 'button-approved' : 'button-quiet'}`}
            onClick={() => onApprove(rec)}
          >
            {approved ? (
              <>
                <Check size={15} /> Marked for review
              </>
            ) : (
              'Mark for review'
            )}
          </button>
        </div>
      </div>
    </article>
  )
}
