import { difficultyColor, workloadSummary } from '../lib/workload'

/* A course's workload as five small bars, filled to its difficulty. Faded when
   it's only an estimate (no student has rated the course yet). */
export default function WorkloadMeter({ workload, height = 9 }) {
  if (!workload) return null
  const filled = Math.round(workload.difficulty)
  const color = difficultyColor(workload.difficulty)
  return (
    <span
      role="img"
      aria-label={workloadSummary(workload)}
      title={workloadSummary(workload)}
      style={{ display: 'inline-flex', alignItems: 'flex-end', gap: '1.5px', opacity: workload.estimated ? 0.45 : 1, flexShrink: 0 }}
    >
      {[1, 2, 3, 4, 5].map(i => (
        <span key={i} style={{
          width: '3px', height: `${Math.round(height * (0.4 + i * 0.12))}px`, borderRadius: '1px',
          backgroundColor: i <= filled ? color : 'rgba(117,104,89,0.25)',
        }} />
      ))}
    </span>
  )
}
