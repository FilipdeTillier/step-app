import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'
import { Workout } from './workout'

export async function stopWorkout(workoutId: number): Promise<Workout> {
  const endpoint = {
    ...endpoints.stopWorkout,
    path: endpoints.stopWorkout.path.replace('{workout_id}', String(workoutId)),
  }
  const response = await apiRequest(endpoint)
  return Workout.parse(response)
}
