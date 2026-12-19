import { ArrowRight, Leaf } from 'lucide-react'
import { PanelTitle } from '../../components/common/PanelTitle.jsx'
import { DemoTag, EmptyInline } from '../../components/common/Feedback.jsx'
import { dateLabel, daysUntil } from '../../utils/dates.js'

export function SpotlightEvent({ event, onNavigate }) {
  return (
    <section className="panel panel-warm spotlight-card">
      <PanelTitle
        eyebrow="FORECAST PARAMETERS"
        title="Next target scenario"
        action={
          <button className="text-link" onClick={() => onNavigate('Event Planner')}>
            Scenarios <ArrowRight size={14} />
          </button>
        }
      />
      {event ? (
        <>
          <div className="spotlight-event-box">
            <span className="days-away">{daysUntil(event.event_date)}</span>
            <h3>
              {event.name}
              {event.is_synthetic && <DemoTag />}
            </h3>
            <p>
              {dateLabel(event.event_date)} · {event.flower_name || 'Any variety'} ·{' '}
              {event.stem_count} stems
            </p>
            <p>Required bloom stage: {event.desired_stage}</p>
          </div>
          <div className="spotlight-footnote">
            <span className="small-sage-dot" />
            Review readiness constraints and supporting batch evidence.
          </div>
        </>
      ) : (
        <EmptyInline
          title="No target scenario defined"
          copy="A target date and required bloom stage will appear here after configuration."
          action={
            <button className="text-link" onClick={() => onNavigate('Event Planner')}>
              Define a target scenario <ArrowRight size={14} />
            </button>
          }
        />
      )}
      <span className="spotlight-accent" aria-hidden="true">
        <Leaf size={104} strokeWidth={0.7} />
      </span>
    </section>
  )
}
