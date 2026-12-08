import { useEffect, useState } from 'react'
import { errorMessage } from '../../api/errorMessage'
import { exerciseLabel } from '../plans/exercises'
import { formatDifference, formatNumber } from './formatNumbers'
import { type ExerciseSummary, type ExerciseTotals, getWorkoutSummary } from './getWorkoutSummary'
import type { Workout } from './workout'

type State =
  | { kind: 'loading' }
  | { kind: 'loaded'; exercises: ExerciseSummary[] }
  | { kind: 'error'; message: string }

export function WorkoutSummary({ workout, onClose }: { workout: Workout; onClose: () => void }) {
  const [state, setState] = useState<State>({ kind: 'loading' })
  const hasPlan = workout.plan_id !== null

  useEffect(() => {
    let cancelled = false
    getWorkoutSummary(workout.id)
      .then((exercises) => {
        if (!cancelled) setState({ kind: 'loaded', exercises })
      })
      .catch((err: unknown) => {
        if (cancelled) return
        setState({ kind: 'error', message: errorMessage(err, 'Nie udało się pobrać podsumowania') })
      })
    return () => {
      cancelled = true
    }
  }, [workout.id])

  const exercises = state.kind === 'loaded' ? state.exercises : []
  const isFirstWithPlan =
    hasPlan && exercises.length > 0 && exercises.every((summary) => summary.previous === null)

  return (
    <section className="flex w-full max-w-md flex-col gap-3">
      <h1 className="text-2xl font-bold text-gray-900">Podsumowanie treningu</h1>
      {state.kind === 'loading' && <p className="text-sm text-gray-500">Ładowanie…</p>}
      {state.kind === 'error' && (
        <p role="alert" className="text-red-600">
          {state.message}
        </p>
      )}
      {state.kind === 'loaded' && exercises.length === 0 && (
        <p className="text-gray-500">Nie zapisano żadnych serii</p>
      )}
      {isFirstWithPlan && <p className="text-gray-600">pierwszy trening z tym planem</p>}
      {exercises.map((summary) => (
        <article key={summary.exercise} className="rounded-lg bg-white p-4 shadow-md">
          <h2 className="font-medium text-gray-900">{exerciseLabel(summary.exercise)}</h2>
          <Totals totals={summary.current} />
          {summary.previous !== null && <Differences current={summary.current} previous={summary.previous} />}
          {hasPlan && !isFirstWithPlan && summary.previous === null && (
            <p className="mt-2 text-sm text-gray-500">brak w poprzednim treningu</p>
          )}
        </article>
      ))}
      <button
        type="button"
        onClick={onClose}
        className="self-center rounded-full bg-gray-900 px-8 py-2 font-bold text-white shadow transition hover:bg-gray-700"
      >
        Zamknij
      </button>
    </section>
  )
}

function Totals({ totals }: { totals: ExerciseTotals }) {
  const items = [
    { label: 'Serie', value: String(totals.sets) },
    { label: 'Powtórzenia', value: String(totals.total_reps) },
    { label: 'Objętość', value: `${formatNumber(totals.volume_kg)} kg` },
    { label: 'Maks. ciężar', value: `${formatNumber(totals.max_weight_kg)} kg` },
  ]
  return (
    <dl className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
      {items.map((item) => (
        <div key={item.label} className="flex justify-between gap-2">
          <dt className="text-gray-500">{item.label}</dt>
          <dd className="tabular-nums text-gray-900">{item.value}</dd>
        </div>
      ))}
    </dl>
  )
}

function Differences({ current, previous }: { current: ExerciseTotals; previous: ExerciseTotals }) {
  const items = [
    { label: 'Serie', value: formatDifference(current.sets, previous.sets, 'serii') },
    { label: 'Powtórzenia', value: formatDifference(current.total_reps, previous.total_reps, 'powt.') },
    { label: 'Objętość', value: formatDifference(current.volume_kg, previous.volume_kg, 'kg objętości') },
    { label: 'Maks. ciężar', value: formatDifference(current.max_weight_kg, previous.max_weight_kg, 'kg') },
  ]
  return (
    <div className="mt-2 border-t border-gray-100 pt-2 text-sm">
      <p className="text-gray-500">Względem poprzedniego treningu z tym planem:</p>
      <ul className="tabular-nums text-gray-900">
        {items.map((item) => (
          <li key={item.label} className="flex justify-between gap-2">
            <span className="text-gray-500">{item.label}</span>
            <span>{item.value}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
