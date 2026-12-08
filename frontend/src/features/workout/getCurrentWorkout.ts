import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'
import { Workout } from './workout'

export async function getCurrentWorkout(): Promise<Workout | null> {
  const response = await apiRequest(endpoints.currentWorkout)
  return Workout.nullable().parse(response)
}
