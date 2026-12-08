import { z } from 'zod'
import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'
import { WorkoutSet } from './workoutSet'

export async function listSets(workoutId: number): Promise<WorkoutSet[]> {
  const endpoint = {
    ...endpoints.listSets,
    path: endpoints.listSets.path.replace('{workout_id}', String(workoutId)),
  }
  const response = await apiRequest(endpoint)
  return z.array(WorkoutSet).parse(response)
}
