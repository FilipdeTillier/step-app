import { useEffect, useState } from 'react'
import { errorMessage } from '../../api/errorMessage'
import { CreatePlanForm } from './CreatePlanForm'
import { listPlans } from './listPlans'
import type { Plan } from './plan'
import { PlanCard } from './PlanCard'

type State =
  | { kind: 'loading' }
  | { kind: 'loaded'; plans: Plan[] }
  | { kind: 'error'; message: string }

export function PlansPage() {
  const [state, setState] = useState<State>({ kind: 'loading' })
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    listPlans()
      .then((plans) => {
        if (!cancelled) setState({ kind: 'loaded', plans })
      })
      .catch((err: unknown) => {
        if (!cancelled) setState({ kind: 'error', message: errorMessage(err, 'Nie udało się pobrać planów') })
      })
    return () => {
      cancelled = true
    }
  }, [refreshKey])

  function handleDeleted(planId: number) {
    setState((current) =>
      current.kind === 'loaded'
        ? { kind: 'loaded', plans: current.plans.filter((plan) => plan.id !== planId) }
        : current,
    )
  }

  return (
    <main className="min-h-screen bg-gray-50 px-4 pt-20 pb-8">
      <div className="mx-auto flex max-w-xl flex-col gap-6">
        <h1 className="text-3xl font-bold text-gray-900">Plany treningowe</h1>
        <CreatePlanForm onCreated={() => setRefreshKey((key) => key + 1)} />
        <section className="flex flex-col gap-3">
          <h2 className="font-bold text-gray-900">Twoje plany</h2>
          {state.kind === 'loading' && <p className="text-sm text-gray-500">Ładowanie…</p>}
          {state.kind === 'error' && (
            <p role="alert" className="text-sm text-red-600">
              {state.message}
            </p>
          )}
          {state.kind === 'loaded' && state.plans.length === 0 && (
            <p className="text-sm text-gray-500">Nie masz jeszcze żadnego planu</p>
          )}
          {state.kind === 'loaded' && state.plans.length > 0 && (
            <ul className="flex flex-col gap-3">
              {state.plans.map((plan) => (
                <PlanCard key={plan.id} plan={plan} onDeleted={handleDeleted} />
              ))}
            </ul>
          )}
        </section>
      </div>
    </main>
  )
}
