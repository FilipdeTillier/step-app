import { useEffect, useState } from 'react'
import { listWorkoutsForDay } from '../workout/listWorkoutsForDay'
import type { Workout } from '../workout/workout'
import { WorkoutIcon } from '../workout/WorkoutIcon'
import { formatActiveTime } from './formatActiveTime'

type State = { kind: 'loading' } | { kind: 'loaded'; workouts: Workout[] } | { kind: 'error' }

function formatClock(isoDateTime: string): string {
  return new Date(isoDateTime).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

export function DayWorkouts({ day }: { day: string }) {
  const [state, setState] = useState<State>({ kind: 'loading' })

  useEffect(() => {
    let cancelled = false
    listWorkoutsForDay(day)
      .then((workouts) => {
        if (!cancelled) setState({ kind: 'loaded', workouts })
      })
      .catch(() => {
        if (!cancelled) setState({ kind: 'error' })
      })
    return () => {
      cancelled = true
    }
  }, [day])

  if (state.kind === 'loading') return <Message text="Ładowanie…" />
  if (state.kind === 'error') return <Message text="Nie udało się pobrać treningów" error />
  if (state.workouts.length === 0) return <Message text="Brak treningów" />

  return (
    <>
      {state.workouts.map((workout) => (
        <tr key={workout.id} className="bg-gray-50 text-gray-600">
          <td className="py-1 pl-6">
            <WorkoutIcon category={workout.category} className="mr-1" />
            {workout.finished_at !== null && formatClock(workout.finished_at)}
            {workout.speed_kmh !== null && <span className="text-gray-400"> · {workout.speed_kmh} km/h</span>}
          </td>
          <td className="py-1 text-right">{workout.points}</td>
          <td className="py-1 text-right">{workout.kcal}</td>
          <td className="py-1 pr-1 text-right">{formatActiveTime(workout.active_seconds)}</td>
        </tr>
      ))}
    </>
  )
}

function Message({ text, error = false }: { text: string; error?: boolean }) {
  return (
    <tr className="bg-gray-50">
      <td colSpan={4} className={`py-1 pl-6 ${error ? 'text-red-600' : 'text-gray-500'}`}>
        {text}
      </td>
    </tr>
  )
}
