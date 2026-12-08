import { formatNumber } from './formatNumbers'
import type { WorkoutSet } from './workoutSet'

export function SetList({ sets }: { sets: WorkoutSet[] }) {
  if (sets.length === 0) return <p className="text-sm text-gray-500">Brak zapisanych serii</p>

  return (
    <ul className="text-sm tabular-nums text-gray-900">
      {sets.map((logged) => (
        <li key={logged.set_number} className="flex justify-between border-t border-gray-100 py-1">
          <span className="text-gray-500">Seria {logged.set_number}</span>
          <span>
            {logged.reps} × {formatNumber(logged.weight_kg)} kg
          </span>
        </li>
      ))}
    </ul>
  )
}
