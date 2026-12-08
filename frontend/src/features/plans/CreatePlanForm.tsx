import { type FormEvent, useState } from 'react'
import { errorMessage } from '../../api/errorMessage'
import { parseDecimal } from '../../api/parseDecimal'
import { createPlan } from './createPlan'
import { DEFAULT_EXERCISE, type Exercise } from './exercises'
import { ExerciseSelect } from './ExerciseSelect'
import { NumberField } from './NumberField'
import { MAX_PLAN_EXERCISES, MAX_PLAN_NAME_LENGTH, type Plan } from './plan'

type ExerciseDraft = {
  key: string
  exercise: Exercise
  sets: string
  reps: string
  weight: string
}

type Status = { kind: 'idle' } | { kind: 'submitting' } | { kind: 'error'; message: string }

const SMALL_BUTTON_CLASS =
  'rounded-lg border border-gray-300 bg-white px-3 py-2 text-gray-600 shadow-sm hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-40'

let nextDraftKey = 0

function newDraft(): ExerciseDraft {
  nextDraftKey += 1
  return { key: String(nextDraftKey), exercise: DEFAULT_EXERCISE, sets: '3', reps: '8', weight: '' }
}

export function CreatePlanForm({ onCreated }: { onCreated: (plan: Plan) => void }) {
  const [name, setName] = useState('')
  const [drafts, setDrafts] = useState<ExerciseDraft[]>(() => [newDraft()])
  const [status, setStatus] = useState<Status>({ kind: 'idle' })
  const submitting = status.kind === 'submitting'

  function update(key: string, change: Partial<ExerciseDraft>) {
    setDrafts((current) => current.map((draft) => (draft.key === key ? { ...draft, ...change } : draft)))
  }

  function move(index: number, offset: -1 | 1) {
    setDrafts((current) => {
      const next = [...current]
      const [moved] = next.splice(index, 1)
      next.splice(index + offset, 0, moved)
      return next
    })
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitting) return
    setStatus({ kind: 'submitting' })
    try {
      const plan = await createPlan({
        name,
        exercises: drafts.map((draft) => ({
          exercise: draft.exercise,
          target_sets: Number(draft.sets),
          target_reps: Number(draft.reps),
          target_weight_kg: parseDecimal(draft.weight),
        })),
      })
      setName('')
      setDrafts([newDraft()])
      setStatus({ kind: 'idle' })
      onCreated(plan)
    } catch (err) {
      setStatus({ kind: 'error', message: errorMessage(err, 'Sprawdź nazwę, serie, powtórzenia i ciężar') })
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4 rounded-lg bg-white p-4 shadow-md">
      <h2 className="font-bold text-gray-900">Nowy plan</h2>
      <label className="flex flex-col gap-1 text-sm text-gray-600">
        Nazwa
        <input
          type="text"
          required
          maxLength={MAX_PLAN_NAME_LENGTH}
          value={name}
          onChange={(event) => setName(event.target.value)}
          disabled={submitting}
          placeholder="np. Nogi"
          className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-base text-gray-900 shadow-sm disabled:opacity-60"
        />
      </label>
      <ol className="flex flex-col gap-3">
        {drafts.map((draft, index) => (
          <li key={draft.key} className="flex flex-col gap-2 rounded-lg bg-gray-50 p-3">
            <div className="flex items-center gap-2">
              <span className="w-6 shrink-0 text-sm text-gray-500">{index + 1}.</span>
              <ExerciseSelect
                value={draft.exercise}
                onChange={(exercise) => update(draft.key, { exercise })}
                disabled={submitting}
              />
              <button
                type="button"
                aria-label={`Przesuń ćwiczenie ${index + 1} w górę`}
                onClick={() => move(index, -1)}
                disabled={submitting || index === 0}
                className={SMALL_BUTTON_CLASS}
              >
                ↑
              </button>
              <button
                type="button"
                aria-label={`Przesuń ćwiczenie ${index + 1} w dół`}
                onClick={() => move(index, 1)}
                disabled={submitting || index === drafts.length - 1}
                className={SMALL_BUTTON_CLASS}
              >
                ↓
              </button>
              <button
                type="button"
                aria-label={`Usuń ćwiczenie ${index + 1}`}
                onClick={() => setDrafts((current) => current.filter(({ key }) => key !== draft.key))}
                disabled={submitting || drafts.length === 1}
                className={SMALL_BUTTON_CLASS}
              >
                ✕
              </button>
            </div>
            <div className="flex gap-2">
              <NumberField
                label="Serie"
                value={draft.sets}
                onChange={(sets) => update(draft.key, { sets })}
                min={1}
                max={100}
                required
                disabled={submitting}
              />
              <NumberField
                label="Powtórzenia"
                value={draft.reps}
                onChange={(reps) => update(draft.key, { reps })}
                min={1}
                max={1000}
                required
                disabled={submitting}
              />
              <NumberField
                label="Ciężar (kg, opcj.)"
                value={draft.weight}
                onChange={(weight) => update(draft.key, { weight })}
                min={0}
                max={9999.99}
                step={0.01}
                disabled={submitting}
              />
            </div>
          </li>
        ))}
      </ol>
      <div className="flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => setDrafts((current) => [...current, newDraft()])}
          disabled={submitting || drafts.length >= MAX_PLAN_EXERCISES}
          className={SMALL_BUTTON_CLASS}
        >
          + Dodaj ćwiczenie ({drafts.length}/{MAX_PLAN_EXERCISES})
        </button>
        <button
          type="submit"
          disabled={submitting || name.trim() === ''}
          className="rounded-full bg-green-600 px-6 py-2 font-bold text-white shadow transition hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting ? 'Zapisuję…' : 'Zapisz plan'}
        </button>
      </div>
      {status.kind === 'error' && (
        <p role="alert" className="text-red-600">
          {status.message}
        </p>
      )}
    </form>
  )
}
