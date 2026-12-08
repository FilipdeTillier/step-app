import { z } from 'zod'
import { Exercise } from './exercises'

export const MAX_PLAN_EXERCISES = 20
export const MAX_PLAN_NAME_LENGTH = 50

export const PlanExercise = z.object({
  position: z.number(),
  exercise: Exercise,
  target_sets: z.number(),
  target_reps: z.number(),
  target_weight_kg: z.number().nullable(),
})
export type PlanExercise = z.infer<typeof PlanExercise>

export const Plan = z.object({
  id: z.number(),
  name: z.string(),
  exercises: z.array(PlanExercise),
  created_at: z.iso.datetime({ offset: true }),
})
export type Plan = z.infer<typeof Plan>
