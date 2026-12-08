import { z } from 'zod'
import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'
import { Plan } from './plan'

export async function listPlans(): Promise<Plan[]> {
  const response = await apiRequest(endpoints.listPlans)
  return z.array(Plan).parse(response)
}
