export const BLOOM_STAGES = [
  'Tight bud',
  'Showing colour',
  'Half-open',
  'Event-ready',
  'Fully open',
]

export const STAGE_DETAILS = {
  'Tight bud': { index: 0, progress: 20, tone: 'brass', short: 'Tight' },
  'Showing colour': { index: 1, progress: 42, tone: 'rose', short: 'Colour' },
  'Half-open': { index: 2, progress: 64, tone: 'rose', short: 'Half' },
  'Event-ready': { index: 3, progress: 86, tone: 'green', short: 'Ready' },
  'Fully open': { index: 4, progress: 100, tone: 'green', short: 'Full' },
}

export function getStageMeta(stage) {
  return (
    STAGE_DETAILS[stage] || {
      index: 0,
      progress: 20,
      tone: 'brass',
      short: stage || 'Unknown',
    }
  )
}
