import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'
import { Plan } from './plan'

export async function getPlan(planId: number): Promise<Plan> {
  const endpoint = {
    ...endpoints.getPlan,
    path: endpoints.getPlan.path.replace('{plan_id}', String(planId)),
  }
  const response = await apiRequest(endpoint)
  return Plan.parse(response)
}
