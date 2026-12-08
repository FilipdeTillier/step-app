import { z } from 'zod'
import workoutCategories from '@common/workout-categories.json'

// Kategorie z common/ (te same co CHECK ck_workouts_category w bazie).
export const WorkoutCategory = z.enum(workoutCategories as [string, ...string[]])
export type WorkoutCategory = z.infer<typeof WorkoutCategory>

export const Workout = z.object({
  id: z.number(),
  category: WorkoutCategory,
  status: z.enum(['ACTIVE', 'PAUSED', 'FINISHED', 'CANCELLED']),
  started_at: z.iso.datetime({ offset: true }),
  last_resumed_at: z.iso.datetime({ offset: true }).nullable(),
  active_seconds: z.number(),
  points: z.number(),
  kcal: z.number(),
  finished_at: z.iso.datetime({ offset: true }).nullable(),
  speed_kmh: z.number().nullable(),
  plan_id: z.number().nullable(),
})
export type Workout = z.infer<typeof Workout>
