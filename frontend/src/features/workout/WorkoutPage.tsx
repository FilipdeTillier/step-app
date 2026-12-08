import { useEffect, useState } from 'react'
import { errorMessage } from '../../api/errorMessage'
import { parseDecimal } from '../../api/parseDecimal'
import { DailyStatsTable } from '../stats/DailyStatsTable'
import { supportsPlan, supportsSpeed } from './categories'
import { CategorySelect } from './CategorySelect'
import { formatDuration } from './formatDuration'
import { getCurrentWorkout } from './getCurrentWorkout'
import { PlanSelect } from './PlanSelect'
import { SetLogger } from './SetLogger'
import { startWorkout } from './startWorkout'
import { stopWorkout } from './stopWorkout'
import { SpeedInput } from './SpeedInput'
import { useActiveTime } from './useActiveTime'
import type { Workout, WorkoutCategory } from './workout'
import { WorkoutIcon } from './WorkoutIcon'
import { WorkoutSummary } from './WorkoutSummary'

const DEFAULT_CATEGORY: WorkoutCategory = 'walk'

type Status =
  | { kind: 'checking' }
  | { kind: 'idle' }
  | { kind: 'starting' }
  | { kind: 'inProgress'; workout: Workout; stopping: boolean; error: string | null }
  | { kind: 'finished'; workout: Workout }
  | { kind: 'error'; message: string }

const INVALID_DATA_MESSAGE = 'Niepoprawne dane treningu (prędkość: 0,1–80 km/h)'

function inProgress(workout: Workout): Status {
  return { kind: 'inProgress', workout, stopping: false, error: null }
}

export function WorkoutPage() {
  const [status, setStatus] = useState<Status>({ kind: 'checking' })
  const [statsRefreshKey, setStatsRefreshKey] = useState(0)
  const [category, setCategory] = useState<WorkoutCategory>(DEFAULT_CATEGORY)
  const [speedText, setSpeedText] = useState('')
  const [planId, setPlanId] = useState<number | null>(null)
  const activeMs = useActiveTime(status.kind === 'inProgress' ? status.workout : null)

  useEffect(() => {
    let cancelled = false
    getCurrentWorkout()
      .then((workout) => {
        if (cancelled) return
        setStatus(workout === null ? { kind: 'idle' } : inProgress(workout))
      })
      .catch((err: unknown) => {
        if (cancelled) return
        setStatus({ kind: 'error', message: errorMessage(err, INVALID_DATA_MESSAGE) })
      })
    return () => {
      cancelled = true
    }
  }, [])

  async function handleStart() {
    setStatus({ kind: 'starting' })
    try {
      const workout = await startWorkout({
        category,
        speed_kmh: parseDecimal(speedText),
        plan_id: supportsPlan(category) ? planId : null,
      })
      setStatus(inProgress(workout))
    } catch (err) {
      setStatus({ kind: 'error', message: errorMessage(err, INVALID_DATA_MESSAGE) })
    }
  }

  function handleCategoryChange(next: WorkoutCategory) {
    setCategory(next)
    if (!supportsSpeed(next)) setSpeedText('')
    if (!supportsPlan(next)) setPlanId(null)
  }

  async function handleStop(workout: Workout) {
    setStatus({ kind: 'inProgress', workout, stopping: true, error: null })
    try {
      const stopped = await stopWorkout(workout.id)
      if (stopped.status === 'CANCELLED') {
        setStatus({ kind: 'error', message: 'Trening anulowany, trwał ponad 12 h' })
      } else if (stopped.category === 'gym') {
        setStatus({ kind: 'finished', workout: stopped })
      } else {
        setStatus({ kind: 'idle' })
      }
      setStatsRefreshKey((key) => key + 1)
    } catch (err) {
      setStatus({ kind: 'inProgress', workout, stopping: false, error: errorMessage(err, INVALID_DATA_MESSAGE) })
    }
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 bg-gray-50 px-4 py-20">
      <DailyStatsTable refreshKey={statsRefreshKey} />
      {status.kind === 'finished' && (
        <WorkoutSummary workout={status.workout} onClose={() => setStatus({ kind: 'idle' })} />
      )}
      {status.kind === 'inProgress' && (
        <>
          <WorkoutIcon category={status.workout.category} className="text-6xl" />
          <p className="font-mono text-5xl font-bold tabular-nums text-gray-900">{formatDuration(activeMs)}</p>
          {status.workout.status === 'PAUSED' && <p className="text-gray-500">Pauza</p>}
          <button
            type="button"
            onClick={() => handleStop(status.workout)}
            disabled={status.stopping}
            className="rounded-full bg-red-600 px-12 py-4 text-2xl font-bold text-white shadow-lg transition hover:bg-red-700 active:scale-95 disabled:cursor-not-allowed disabled:opacity-60"
          >
            Stop
          </button>
          {status.error !== null && <p className="text-red-600">{status.error}</p>}
          {status.workout.category === 'gym' && <SetLogger workout={status.workout} />}
        </>
      )}
      {status.kind !== 'inProgress' && status.kind !== 'finished' && (
        <>
          <CategorySelect
            value={category}
            onChange={handleCategoryChange}
            disabled={status.kind === 'checking' || status.kind === 'starting'}
          />
          {supportsSpeed(category) && (
            <SpeedInput
              value={speedText}
              onChange={setSpeedText}
              disabled={status.kind === 'checking' || status.kind === 'starting'}
            />
          )}
          {supportsPlan(category) && (
            <PlanSelect
              value={planId}
              onChange={setPlanId}
              disabled={status.kind === 'checking' || status.kind === 'starting'}
            />
          )}
          <button
            type="button"
            onClick={handleStart}
            disabled={status.kind === 'checking' || status.kind === 'starting'}
            className="rounded-full bg-green-600 px-12 py-4 text-2xl font-bold text-white shadow-lg transition hover:bg-green-700 active:scale-95 disabled:cursor-not-allowed disabled:opacity-60"
          >
            Start
          </button>
        </>
      )}
      {status.kind === 'error' && <p className="text-red-600">{status.message}</p>}
    </main>
  )
}
