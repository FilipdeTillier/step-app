import { z } from 'zod'
import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'
import { Workout, WorkoutCategory } from './workout'

// Body requestu startu treningu. user_id nie jest wysyłany – backend weźmie go z tokena.
// Pozostałe kolumny (status, active_seconds, points, kcal, ...) ustawia backend/baza.
export const StartWorkoutRequest = z.object({
  category: WorkoutCategory,
  speed_kmh: z.number().positive().max(80).nullable(),
  plan_id: z.number().nullable(),
})
export type StartWorkoutRequest = z.infer<typeof StartWorkoutRequest>

export async function startWorkout(input: StartWorkoutRequest): Promise<Workout> {
  const body = StartWorkoutRequest.parse(input)
  const response = await apiRequest(endpoints.startWorkout, body)
  return Workout.parse(response)
}
