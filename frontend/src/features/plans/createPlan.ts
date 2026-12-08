import { z } from 'zod'
import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'
import { Exercise } from './exercises'
import { MAX_PLAN_EXERCISES, MAX_PLAN_NAME_LENGTH, Plan } from './plan'

export const CreatePlanRequest = z.object({
  name: z.string().trim().min(1).max(MAX_PLAN_NAME_LENGTH),
  exercises: z
    .array(
      z.object({
        exercise: Exercise,
        target_sets: z.number().int().positive().max(100),
        target_reps: z.number().int().positive().max(1000),
        target_weight_kg: z.number().nonnegative().max(9999.99).nullable(),
      }),
    )
    .min(1)
    .max(MAX_PLAN_EXERCISES),
})
export type CreatePlanRequest = z.infer<typeof CreatePlanRequest>

export async function createPlan(input: CreatePlanRequest): Promise<Plan> {
  const body = CreatePlanRequest.parse(input)
  const response = await apiRequest(endpoints.createPlan, body)
  return Plan.parse(response)
}
