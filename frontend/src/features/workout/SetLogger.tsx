import { useEffect, useState } from 'react'
import { ApiError } from '../../api/client'
import { errorMessage } from '../../api/errorMessage'
import { DEFAULT_EXERCISE, type Exercise, exerciseLabel } from '../plans/exercises'
import { ExerciseSelect } from '../plans/ExerciseSelect'
import { formatTarget } from '../plans/formatTarget'
import { getPlan } from '../plans/getPlan'
import type { Plan } from '../plans/plan'
import { listSets } from './listSets'
import { SetForm } from './SetForm'
import { SetList } from './SetList'
import type { Workout } from './workout'
import type { WorkoutSet } from './workoutSet'

type State =
  | { kind: 'loading' }
  | { kind: 'loaded'; plan: Plan | null; sets: WorkoutSet[] }
  | { kind: 'error'; message: string }

const CARD_CLASS = 'flex flex-col gap-2 rounded-lg bg-white p-4 shadow-md'

async function getPlanIfExists(planId: number | null): Promise<Plan | null> {
  if (planId === null) return null
  try {
    return await getPlan(planId)
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) return null
    throw err
  }
}

function distinctExercises(items: { exercise: Exercise }[]): Exercise[] {
  return [...new Set(items.map((item) => item.exercise))]
}

export function SetLogger({ workout }: { workout: Workout }) {
  const { id: workoutId, plan_id: planId } = workout
  const [state, setState] = useState<State>({ kind: 'loading' })

  useEffect(() => {
    let cancelled = false
    Promise.all([getPlanIfExists(planId), listSets(workoutId)])
      .then(([plan, sets]) => {
        if (!cancelled) setState({ kind: 'loaded', plan, sets })
      })
      .catch((err: unknown) => {
        if (!cancelled) setState({ kind: 'error', message: errorMessage(err, 'Nie udało się pobrać serii') })
      })
    return () => {
      cancelled = true
    }
  }, [workoutId, planId])

  function handleLogged(logged: WorkoutSet) {
    setState((current) =>
      current.kind === 'loaded' ? { ...current, sets: [...current.sets, logged] } : current,
    )
  }

  if (state.kind === 'loading') return <p className="text-sm text-gray-500">Ładowanie…</p>
  if (state.kind === 'error') {
    return (
      <p role="alert" className="text-red-600">
        {state.message}
      </p>
    )
  }

  return (
    <section aria-label="Serie" className="flex w-full max-w-md flex-col gap-3">
      {state.plan === null ? (
        <FreeLogger workoutId={workoutId} sets={state.sets} onLogged={handleLogged} />
      ) : (
        <PlanLogger workoutId={workoutId} plan={state.plan} sets={state.sets} onLogged={handleLogged} />
      )}
    </section>
  )
}

type LoggerProps = {
  workoutId: number
  sets: WorkoutSet[]
  onLogged: (workoutSet: WorkoutSet) => void
}

function PlanLogger({ workoutId, plan, sets, onLogged }: LoggerProps & { plan: Plan }) {
  return (
    <>
      <h2 className="font-bold break-words text-gray-900">{plan.name}</h2>
      {distinctExercises(plan.exercises).map((exercise) => {
        const targets = plan.exercises.filter((item) => item.exercise === exercise)
        return (
          <article key={exercise} className={CARD_CLASS}>
            <div className="flex justify-between gap-2">
              <h3 className="font-medium text-gray-900">{exerciseLabel(exercise)}</h3>
              <p className="text-right text-sm text-gray-500">Cel: {targets.map(formatTarget).join(', ')}</p>
            </div>
            <SetList sets={sets.filter((logged) => logged.exercise === exercise)} />
            <SetForm
              workoutId={workoutId}
              exercise={exercise}
              initialReps={targets[0].target_reps}
              initialWeightKg={targets[0].target_weight_kg}
              onLogged={onLogged}
            />
          </article>
        )
      })}
    </>
  )
}

function FreeLogger({ workoutId, sets, onLogged }: LoggerProps) {
  const [exercise, setExercise] = useState<Exercise>(DEFAULT_EXERCISE)

  return (
    <>
      <div className={CARD_CLASS}>
        <ExerciseSelect value={exercise} onChange={setExercise} />
        <SetForm workoutId={workoutId} exercise={exercise} onLogged={onLogged} />
      </div>
      {distinctExercises(sets).map((logged) => (
        <article key={logged} className={CARD_CLASS}>
          <h3 className="font-medium text-gray-900">{exerciseLabel(logged)}</h3>
          <SetList sets={sets.filter((item) => item.exercise === logged)} />
        </article>
      ))}
    </>
  )
}
