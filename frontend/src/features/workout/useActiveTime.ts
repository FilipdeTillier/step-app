import { useEffect, useState } from 'react'
import type { Workout } from './workout'

export function useActiveTime(workout: Workout | null): number {
  const [now, setNow] = useState(() => Date.now())
  const isTicking = workout?.status === 'ACTIVE'

  useEffect(() => {
    if (!isTicking) return

    let frameId = requestAnimationFrame(function tick() {
      setNow(Date.now())
      frameId = requestAnimationFrame(tick)
    })
    return () => cancelAnimationFrame(frameId)
  }, [isTicking])

  if (workout === null) return 0
  const savedMs = workout.active_seconds * 1000
  if (workout.status !== 'ACTIVE' || workout.last_resumed_at === null) return savedMs
  return savedMs + Math.max(0, now - Date.parse(workout.last_resumed_at))
}
