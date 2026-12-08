import { useState } from 'react'
import { errorMessage } from '../../api/errorMessage'
import { deletePlan } from './deletePlan'
import { exerciseLabel } from './exercises'
import { formatTarget } from './formatTarget'
import type { Plan } from './plan'

type Status = { kind: 'idle' } | { kind: 'deleting' } | { kind: 'error'; message: string }

export function PlanCard({ plan, onDeleted }: { plan: Plan; onDeleted: (planId: number) => void }) {
  const [status, setStatus] = useState<Status>({ kind: 'idle' })
  const deleting = status.kind === 'deleting'

  async function handleDelete() {
    setStatus({ kind: 'deleting' })
    try {
      await deletePlan(plan.id)
      onDeleted(plan.id)
    } catch (err) {
      setStatus({ kind: 'error', message: errorMessage(err, 'Nie udało się usunąć planu') })
    }
  }

  return (
    <li className="rounded-lg bg-white p-4 shadow-md">
      <div className="flex items-start justify-between gap-2">
        <h3 className="min-w-0 font-bold break-words text-gray-900">{plan.name}</h3>
        <button
          type="button"
          onClick={handleDelete}
          disabled={deleting}
          aria-label={`Usuń plan ${plan.name}`}
          className="shrink-0 text-sm text-red-600 hover:underline disabled:cursor-not-allowed disabled:opacity-60"
        >
          {deleting ? 'Usuwam…' : 'Usuń'}
        </button>
      </div>
      <ol className="mt-2 text-sm text-gray-600">
        {plan.exercises.map((item) => (
          <li key={item.position} className="flex justify-between gap-2">
            <span>
              {item.position}. {exerciseLabel(item.exercise)}
            </span>
            <span className="tabular-nums">{formatTarget(item)}</span>
          </li>
        ))}
      </ol>
      {status.kind === 'error' && (
        <p role="alert" className="mt-2 text-sm text-red-600">
          {status.message}
        </p>
      )}
    </li>
  )
}
