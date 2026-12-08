import { z } from 'zod'
import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'
import { Exercise } from '../plans/exercises'

export const ExerciseTotals = z.object({
  sets: z.number(),
  total_reps: z.number(),
  volume_kg: z.number(),
  max_weight_kg: z.number(),
})
export type ExerciseTotals = z.infer<typeof ExerciseTotals>

export const ExerciseSummary = z.object({
  exercise: Exercise,
  current: ExerciseTotals,
  previous: ExerciseTotals.nullable(),
})
export type ExerciseSummary = z.infer<typeof ExerciseSummary>

export async function getWorkoutSummary(workoutId: number): Promise<ExerciseSummary[]> {
  const endpoint = {
    ...endpoints.workoutSummary,
    path: endpoints.workoutSummary.path.replace('{workout_id}', String(workoutId)),
  }
  const response = await apiRequest(endpoint)
  return z.array(ExerciseSummary).parse(response)
}
