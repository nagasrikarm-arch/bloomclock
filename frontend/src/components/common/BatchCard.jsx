import { ChevronRight, Flower2 } from 'lucide-react'
import { dateLabel } from '../../utils/dates.js'
import { getStageMeta } from '../../utils/stages.js'
import { DemoTag } from './Feedback.jsx'

export function BatchCard({ batch, onClick }) {
  const stage = batch.latest_observed_stage || batch.current_stage
  const stageMeta = getStageMeta(stage)
  return (
    <button className="batch-card" onClick={() => onClick(batch)}>
      <div className="batch-card-top">
        <span className="batch-flower-icon">
          <Flower2 size={18} />
        </span>
        <span className="batch-id">
          BATCH ID · {batch.id}
          {batch.is_synthetic && <DemoTag />}
        </span>
        <ChevronRight size={16} className="batch-chevron" />
      </div>
      <h3>{batch.flower}</h3>
      <p>{batch.cultivar || 'Cultivar not specified'}</p>
      <div className="stage-line">
        <span className={`stage-pill tone-${stageMeta.tone}`}>{stage}</span>
        <strong>
          {batch.quantity}
          <small> stems</small>
        </strong>
      </div>
      <div
        className="stage-progress-track"
        role="img"
        aria-label={`Bloom stage ${stage}, ${stageMeta.progress}% through the bloom cycle`}
      >
        <div
          className={`stage-progress-fill tone-${stageMeta.tone}`}
          style={{ width: `${stageMeta.progress}%` }}
        />
      </div>
      <div className="batch-meta">
        <span>Arrived {dateLabel(batch.received_date, { month: 'short', day: 'numeric' })}</span>
        <span>{batch.supplier || 'Source not listed'}</span>
      </div>
    </button>
  )
}
