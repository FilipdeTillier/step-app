import { z } from 'zod'
import { Exercise } from '../plans/exercises'

export const WorkoutSet = z.object({
  exercise: Exercise,
  set_number: z.number(),
  reps: z.number(),
  weight_kg: z.number(),
})
export type WorkoutSet = z.infer<typeof WorkoutSet>
