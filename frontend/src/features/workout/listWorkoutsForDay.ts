import { z } from 'zod'
import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'
import { Workout } from './workout'

export async function listWorkoutsForDay(day: string): Promise<Workout[]> {
  const endpoint = {
    ...endpoints.listWorkouts,
    path: `${endpoints.listWorkouts.path}?day=${encodeURIComponent(day)}`,
  }
  const response = await apiRequest(endpoint)
  return z.array(Workout).parse(response)
}
