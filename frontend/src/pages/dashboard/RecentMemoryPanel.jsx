import { ArrowRight, Brain } from 'lucide-react'
import { PanelTitle } from '../../components/common/PanelTitle.jsx'
import { DemoTag, EmptyInline } from '../../components/common/Feedback.jsx'
import { dateLabel } from '../../utils/dates.js'

export function RecentMemoryPanel({
  memoryStatus,
  memoryActivity,
  memoryActivityError,
  onNavigate,
}) {
  return (
    <section className="panel activity-panel">
      <PanelTitle
        eyebrow="EXPERIENTIAL MEMORY · RETAIN / RECALL / REFLECT / LEARN"
        title="Recent analytical activity"
        action={
          <button className="text-link" onClick={() => onNavigate('Memory Centre')}>
            Experience memory <ArrowRight size={14} />
          </button>
        }
      />
      <div className="memory-connection">
        <span
          className={`connection-indicator ${
            memoryStatus?.status === 'connected' ? 'connected' : ''
          }`}
        />
        <div>
          <strong>Hindsight {memoryStatus?.status || 'status unknown'}</strong>
          <span>{memoryStatus?.message || 'Connection status is not available.'}</span>
        </div>
      </div>
      {memoryActivityError ? (
        <div className="state-box error-state" role="status">
          <strong>Recent memory activity could not be loaded</strong>
          <span>{memoryActivityError}</span>
        </div>
      ) : (
        <div className="remembered-count">
          <strong>{memoryActivity.length}</strong>
          <span>recent SQLite records · Hindsight retention is not implied</span>
        </div>
      )}
      <p>
        RETAIN recorded observations and outcomes · RECALL comparable experiences · REFLECT on
        evidence · LEARN from confirmed retention. No model training is implied.
      </p>
      {memoryStatus && memoryStatus.status !== 'connected' && (
        <div className="memory-offline-note">
          Memory service unavailable. Structured batch data remains accessible, but historical
          experience retrieval is temporarily unavailable.
        </div>
      )}
      {!memoryActivityError && memoryActivity.length ? (
        memoryActivity.slice(0, 3).map((item, index) => (
          <div className="activity-row" key={`${item.kind}-${item.batch_id}-${index}`}>
            <span className="activity-icon">
              <Brain size={15} />
            </span>
            <div>
              <strong>
                {item.kind === 'outcome' ? 'Outcome recorded' : 'Bloom-stage observation'}
                {item.is_synthetic === 1 && <DemoTag />}
              </strong>
              <small>
                {item.flower} {item.cultivar} · Batch #{item.batch_id || '—'} · {item.detail}
              </small>
            </div>
            <time>{dateLabel(item.activity_date, { month: 'short', day: 'numeric' })}</time>
          </div>
        ))
      ) : !memoryActivityError ? (
        <EmptyInline
          title="No recorded experiences yet"
          copy="No recent SQLite activity is listed. Hindsight retention is reported only after the service confirms it."
        />
      ) : null}
      <div className="activity-footnote">
        <span className="small-sage-dot" /> Local records are shown here; Hindsight retention is
        only confirmed after a successful backend response.
      </div>
    </section>
  )
}
