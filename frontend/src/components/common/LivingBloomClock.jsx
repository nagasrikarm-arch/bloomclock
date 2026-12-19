import { useEffect, useMemo, useRef, useState } from 'react'
import { ArrowRight } from 'lucide-react'
import { PanelTitle } from './PanelTitle.jsx'
import { BLOOM_STAGES, getStageMeta } from '../../utils/stages.js'

const OUTER_RADIUS = 172
const OUTER_CIRCUMFERENCE = 2 * Math.PI * OUTER_RADIUS
const ORBIT_RADIUS = 134

export function LivingBloomClock({ batches = [], upcoming = [], onNavigate }) {
  const dialRef = useRef(null)
  const [selectedStage, setSelectedStage] = useState(null)
  const initialRaw = (() => {
    const now = new Date()
    return (now.getMinutes() * 60 + now.getSeconds()) * 6
  })()
  const sweepLastRef = useRef(initialRaw)
  const sweepWrapRef = useRef(0)
  const [sweepDeg, setSweepDeg] = useState(initialRaw)

  useEffect(() => {
    if (typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      return undefined
    }
    const timer = window.setInterval(() => {
      const now = new Date()
      const raw = (now.getMinutes() * 60 + now.getSeconds()) * 6
      // Keep the hand moving forward: wrap the extra revolution instead of snapping back.
      if (raw < sweepLastRef.current - 180) sweepWrapRef.current += 1
      sweepLastRef.current = raw
      setSweepDeg(raw + sweepWrapRef.current * 360)
    }, 1000)
    return () => window.clearInterval(timer)
  }, [])

  const stageCounts = useMemo(() => {
    const counts = Object.fromEntries(BLOOM_STAGES.map((stage) => [stage, 0]))
    for (const batch of batches) {
      const stage = batch.latest_observed_stage || batch.current_stage
      if (stage in counts) counts[stage] += 1
    }
    return counts
  }, [batches])

  const totalStems = useMemo(
    () => batches.reduce((sum, batch) => sum + (Number(batch.quantity) || 0), 0),
    [batches],
  )

  const readyCount = useMemo(
    () =>
      batches.filter((batch) => {
        const stage = batch.latest_observed_stage || batch.current_stage
        return stage === 'Half-open' || stage === 'Event-ready'
      }).length,
    [batches],
  )

  const activeCount = selectedStage ? stageCounts[selectedStage] || 0 : batches.length
  const hasStock = batches.length > 0
  const rawRatio = !hasStock
    ? 0
    : selectedStage
      ? activeCount / batches.length
      : readyCount / batches.length
  // Empty stock or an empty stage selection draws no arc at all.
  const activeRatio = rawRatio > 0 ? Math.max(0.06, Math.min(1, rawRatio)) : 0

  const dashOffset = OUTER_CIRCUMFERENCE * (1 - activeRatio)
  const activeTone = selectedStage ? getStageMeta(selectedStage).tone : 'green'
  const arcColor =
    activeTone === 'rose'
      ? 'var(--rose-quartz)'
      : activeTone === 'brass'
        ? 'var(--antique-brass)'
        : 'var(--botanical-green)'

  function handlePointerMove(event) {
    if (!dialRef.current) return
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return
    const rect = event.currentTarget.getBoundingClientRect()
    const nx = (event.clientX - rect.left) / rect.width - 0.5
    const ny = (event.clientY - rect.top) / rect.height - 0.5
    dialRef.current.style.setProperty('--px', `${(nx * 10).toFixed(2)}px`)
    dialRef.current.style.setProperty('--py', `${(ny * 10).toFixed(2)}px`)
  }

  function handlePointerLeave() {
    if (!dialRef.current) return
    dialRef.current.style.setProperty('--px', '0px')
    dialRef.current.style.setProperty('--py', '0px')
  }

  const nextEvent = upcoming[0]

  return (
    <section className="panel bento-clock-tile" aria-label="The Living Bloom Clock">
      <PanelTitle
        eyebrow="BLOOM-STAGE PROGRESSION"
        title="Observed stage distribution"
        action={
          <button className="text-link" onClick={() => onNavigate('Batch Inventory')}>
            Inspect batch data <ArrowRight size={14} />
          </button>
        }
      />

      <div
        className="clock-stage"
        onMouseMove={handlePointerMove}
        onMouseLeave={handlePointerLeave}
      >
        <div className="clock-dial-wrap" ref={dialRef}>
          <svg
            className="clock-svg"
            viewBox="0 0 400 400"
            role="group"
            aria-label={`Living Bloom Clock showing ${batches.length} batches and ${totalStems} stems`}
          >
            {/* Outer porcelain ring & 12 studio tick marks */}
            <circle
              cx="200"
              cy="200"
              r={OUTER_RADIUS}
              fill="none"
              stroke="var(--border-subtle)"
              strokeWidth="1.25"
            />
            {Array.from({ length: 12 }).map((_, idx) => {
              const angle = (idx * 30 - 90) * (Math.PI / 180)
              const major = idx % 3 === 0
              const r1 = OUTER_RADIUS - (major ? 10 : 5)
              const r2 = OUTER_RADIUS + 2
              return (
                <line
                  key={idx}
                  x1={200 + Math.cos(angle) * r1}
                  y1={200 + Math.sin(angle) * r1}
                  x2={200 + Math.cos(angle) * r2}
                  y2={200 + Math.sin(angle) * r2}
                  stroke={major ? 'var(--antique-brass)' : 'var(--border-strong)'}
                  strokeWidth={major ? 1.8 : 1}
                  strokeLinecap="round"
                />
              )
            })}

            {/* Animated readiness / stage progress arc */}
            <circle
              className="clock-arc-transition"
              cx="200"
              cy="200"
              r={OUTER_RADIUS}
              fill="none"
              stroke={arcColor}
              strokeWidth="3.5"
              strokeLinecap="round"
              strokeDasharray={OUTER_CIRCUMFERENCE}
              strokeDashoffset={dashOffset}
              transform="rotate(-90 200 200)"
            />

            {/* Middle Rose Quartz orbital ring */}
            <g className="clock-orbit-ring">
              <circle
                cx="200"
                cy="200"
                r={ORBIT_RADIUS}
                fill="none"
                stroke="var(--rose-quartz-border)"
                strokeWidth="1.25"
                strokeDasharray="4 6"
              />
              {BLOOM_STAGES.map((stage, idx) => {
                const theta = ((idx * 72 - 90) * Math.PI) / 180
                const x = 200 + Math.cos(theta) * ORBIT_RADIUS
                const y = 200 + Math.sin(theta) * ORBIT_RADIUS
                const hasStock = stageCounts[stage] > 0
                const isSelected = selectedStage === stage
                return (
                  <g
                    key={stage}
                    className="clock-node-btn"
                    role="button"
                    tabIndex={0}
                    aria-pressed={isSelected}
                    aria-label={`${stage}: ${stageCounts[stage]} ${
                      stageCounts[stage] === 1 ? 'batch' : 'batches'
                    }`}
                    onClick={() => setSelectedStage(isSelected ? null : stage)}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter' || event.key === ' ') {
                        event.preventDefault()
                        setSelectedStage(isSelected ? null : stage)
                      }
                    }}
                  >
                    <circle
                      cx={x}
                      cy={y}
                      r={isSelected ? 10 : hasStock ? 7 : 5}
                      fill={
                        isSelected
                          ? 'var(--botanical-green-soft)'
                          : hasStock
                            ? 'var(--rose-quartz-soft)'
                            : 'var(--surface-card)'
                      }
                      stroke={
                        isSelected
                          ? 'var(--botanical-green)'
                          : hasStock
                            ? 'var(--rose-quartz)'
                            : 'var(--border-strong)'
                      }
                      strokeWidth="1.5"
                    />
                    <circle
                      cx={x}
                      cy={y}
                      r={isSelected ? 3.5 : 2.2}
                      fill={
                        isSelected
                          ? 'var(--botanical-green-deep)'
                          : hasStock
                            ? 'var(--rose-quartz-deep)'
                            : 'var(--text-faint)'
                      }
                    />
                  </g>
                )
              })}
            </g>

            {/* Inner Antique Brass precision ring */}
            <g className="clock-brass-ring">
              <circle
                cx="200"
                cy="200"
                r="98"
                fill="none"
                stroke="var(--antique-brass-border)"
                strokeWidth="1.2"
                strokeDasharray="2 5"
              />
            </g>

            {/* Real-time sweep hand */}
            <g
              className="clock-sweep-group"
              style={{ transform: `rotate(${sweepDeg}deg)` }}
            >
              <line
                x1="200"
                y1="200"
                x2="200"
                y2="46"
                stroke="var(--antique-brass)"
                strokeWidth="1.2"
                strokeOpacity="0.65"
                strokeLinecap="round"
              />
              <circle cx="200" cy="46" r="3" fill="var(--antique-brass)" />
            </g>

            {/* Central focal calyx / horological jewel */}
            <g className="clock-core-pulse">
              <circle
                cx="200"
                cy="200"
                r="74"
                fill="var(--surface-card)"
                stroke="var(--border-subtle)"
                strokeWidth="1"
              />
              <circle
                cx="200"
                cy="200"
                r="64"
                fill="none"
                stroke="var(--rose-quartz-border)"
                strokeWidth="0.9"
              />
            </g>
          </svg>

          <div className="clock-center-readout">
            <span className="clock-center-eyebrow">
              {selectedStage ? getStageMeta(selectedStage).short : 'BATCH STATUS'}
            </span>
            <strong className="clock-center-value">{activeCount}</strong>
            <span className="clock-center-label">
              {selectedStage
                ? `${activeCount === 1 ? 'batch' : 'batches'} in ${selectedStage.toLowerCase()}`
                : hasStock
                  ? `${totalStems} stems · ${readyCount} in readiness stages`
                  : 'Add a batch record to begin'}
            </span>
          </div>
        </div>
      </div>

      <div className="clock-stage-pills" role="group" aria-label="Filter clock by bloom stage">
        {BLOOM_STAGES.map((stage) => {
          const isSelected = selectedStage === stage
          return (
            <button
              key={stage}
              type="button"
              className={`clock-stage-pill ${isSelected ? 'is-selected' : ''}`}
              aria-pressed={isSelected}
              onClick={() => setSelectedStage(isSelected ? null : stage)}
            >
              {stage} <span>{stageCounts[stage]}</span>
            </button>
          )
        })}
      </div>

      <div className="clock-footer-meta">
        <span>
          {nextEvent
            ? `Next target scenario: ${nextEvent.name} (${nextEvent.stem_count} stems)`
            : 'No active prediction scenarios'}
        </span>
        <span>
          {selectedStage
            ? 'Select the stage again to reset'
            : 'Select a stage to inspect source records'}
        </span>
      </div>
    </section>
  )
}
