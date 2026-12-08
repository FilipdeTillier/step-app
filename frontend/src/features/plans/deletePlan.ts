import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'

export async function deletePlan(planId: number): Promise<void> {
  await apiRequest({
    ...endpoints.deletePlan,
    path: endpoints.deletePlan.path.replace('{plan_id}', String(planId)),
  })
}
