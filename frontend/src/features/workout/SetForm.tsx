import { type FormEvent, useState } from 'react'
import { errorMessage } from '../../api/errorMessage'
import { parseDecimal } from '../../api/parseDecimal'
import type { Exercise } from '../plans/exercises'
import { NumberField } from '../plans/NumberField'
import { logSet } from './logSet'
import type { WorkoutSet } from './workoutSet'

type Status = { kind: 'idle' } | { kind: 'submitting' } | { kind: 'error'; message: string }

type Props = {
  workoutId: number
  exercise: Exercise
  initialReps?: number
  initialWeightKg?: number | null
  onLogged: (workoutSet: WorkoutSet) => void
}

export function SetForm({ workoutId, exercise, initialReps, initialWeightKg, onLogged }: Props) {
  const [reps, setReps] = useState(initialReps?.toString() ?? '')
  const [weight, setWeight] = useState(initialWeightKg?.toString() ?? '')
  const [status, setStatus] = useState<Status>({ kind: 'idle' })
  const submitting = status.kind === 'submitting'

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitting) return
    const weightKg = parseDecimal(weight)
    if (weightKg === null) return
    setStatus({ kind: 'submitting' })
    try {
      const logged = await logSet(workoutId, { exercise, reps: Number(reps), weight_kg: weightKg })
      setStatus({ kind: 'idle' })
      onLogged(logged)
    } catch (err) {
      setStatus({ kind: 'error', message: errorMessage(err, 'Sprawdź powtórzenia i ciężar') })
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-2">
      <div className="flex items-end gap-2">
        <NumberField
          label="Powtórzenia"
          value={reps}
          onChange={setReps}
          min={1}
          max={1000}
          required
          disabled={submitting}
        />
        <NumberField
          label="Ciężar (kg)"
          value={weight}
          onChange={setWeight}
          min={0}
          max={9999.99}
          step={0.01}
          required
          disabled={submitting}
        />
        <button
          type="submit"
          disabled={submitting || reps.trim() === '' || weight.trim() === ''}
          className="shrink-0 rounded-lg bg-green-600 px-4 py-2 font-bold text-white shadow transition hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting ? 'Zapisuję…' : 'Zapisz serię'}
        </button>
      </div>
      {status.kind === 'error' && (
        <p role="alert" className="text-sm text-red-600">
          {status.message}
        </p>
      )}
    </form>
  )
}
