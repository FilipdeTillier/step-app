import { Fragment, useEffect, useState } from 'react'
import { type DayStats, getDailyStats } from './dailyStats'
import { DayWorkouts } from './DayWorkouts'
import { formatActiveTime } from './formatActiveTime'

type State =
  | { kind: 'loading' }
  | { kind: 'loaded'; days: DayStats[] }
  | { kind: 'error' }

export function DailyStatsTable({ refreshKey }: { refreshKey: number }) {
  const [state, setState] = useState<State>({ kind: 'loading' })
  const [expandedDay, setExpandedDay] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    getDailyStats()
      .then((days) => {
        if (!cancelled) setState({ kind: 'loaded', days })
      })
      .catch(() => {
        if (!cancelled) setState({ kind: 'error' })
      })
    return () => {
      cancelled = true
    }
  }, [refreshKey])

  function toggle(day: string) {
    setExpandedDay((current) => (current === day ? null : day))
  }

  return (
    <section className="order-last w-full max-w-md overflow-y-auto xl:fixed xl:top-4 xl:right-4 xl:max-h-[80vh] xl:w-96 rounded-lg bg-white p-4 shadow-md">
      <h2 className="mb-2 font-bold text-gray-900">Statystyki dzienne</h2>
      {state.kind === 'loading' && <p className="text-sm text-gray-500">Ładowanie…</p>}
      {state.kind === 'error' && <p className="text-sm text-red-600">Nie udało się pobrać statystyk</p>}
      {state.kind === 'loaded' && state.days.length === 0 && (
        <p className="text-sm text-gray-500">Brak zakończonych treningów</p>
      )}
      {state.kind === 'loaded' && state.days.length > 0 && (
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-gray-500">
              <th className="py-1 font-medium">Dzień</th>
              <th className="py-1 text-right font-medium">Punkty</th>
              <th className="py-1 text-right font-medium">kcal</th>
              <th className="py-1 text-right font-medium">Czas</th>
            </tr>
          </thead>
          <tbody className="tabular-nums text-gray-900">
            {state.days.map((stats) => {
              const expanded = expandedDay === stats.day
              return (
                <Fragment key={stats.day}>
                  <tr className="border-t border-gray-100">
                    <td className="py-1">
                      <button
                        type="button"
                        onClick={() => toggle(stats.day)}
                        aria-expanded={expanded}
                        className="flex items-center gap-1 hover:text-green-700"
                      >
                        <span className={`inline-block transition-transform ${expanded ? 'rotate-90' : ''}`}>▸</span>
                        {stats.day}
                      </button>
                    </td>
                    <td className="py-1 text-right">{stats.points}</td>
                    <td className="py-1 text-right">{stats.kcal}</td>
                    <td className="py-1 text-right">{formatActiveTime(stats.active_seconds)}</td>
                  </tr>
                  {expanded && <DayWorkouts key={`${stats.day}-${refreshKey}`} day={stats.day} />}
                </Fragment>
              )
            })}
          </tbody>
        </table>
      )}
    </section>
  )
}
