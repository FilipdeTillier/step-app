import { z } from 'zod'
import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'
import { Exercise } from '../plans/exercises'
import { WorkoutSet } from './workoutSet'

export const LogSetRequest = z.object({
  exercise: Exercise,
  reps: z.number().int().positive().max(1000),
  weight_kg: z.number().nonnegative().max(9999.99),
})
export type LogSetRequest = z.infer<typeof LogSetRequest>

export async function logSet(workoutId: number, input: LogSetRequest): Promise<WorkoutSet> {
  const body = LogSetRequest.parse(input)
  const endpoint = {
    ...endpoints.logSet,
    path: endpoints.logSet.path.replace('{workout_id}', String(workoutId)),
  }
  const response = await apiRequest(endpoint, body)
  return WorkoutSet.parse(response)
}
