import { useEffect, useState } from 'react'
import { listPlans } from '../plans/listPlans'
import type { Plan } from '../plans/plan'

type State = { kind: 'loading' } | { kind: 'loaded'; plans: Plan[] } | { kind: 'error' }

type Props = {
  value: number | null
  onChange: (planId: number | null) => void
  disabled?: boolean
}

export function PlanSelect({ value, onChange, disabled = false }: Props) {
  const [state, setState] = useState<State>({ kind: 'loading' })

  useEffect(() => {
    let cancelled = false
    listPlans()
      .then((plans) => {
        if (!cancelled) setState({ kind: 'loaded', plans })
      })
      .catch(() => {
        if (!cancelled) setState({ kind: 'error' })
      })
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <label className="flex w-72 flex-col items-center gap-1 text-sm text-gray-600">
      Plan (opcjonalnie)
      <select
        value={value ?? ''}
        onChange={(event) => onChange(event.target.value === '' ? null : Number(event.target.value))}
        disabled={disabled || state.kind !== 'loaded'}
        className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2 text-lg text-gray-900 shadow-sm disabled:opacity-60"
      >
        <option value="">{state.kind === 'loading' ? 'Ładowanie…' : 'Bez planu'}</option>
        {state.kind === 'loaded' &&
          state.plans.map((plan) => (
            <option key={plan.id} value={plan.id}>
              {plan.name}
            </option>
          ))}
      </select>
      {state.kind === 'error' && <span className="text-red-600">Nie udało się pobrać planów</span>}
    </label>
  )
}
