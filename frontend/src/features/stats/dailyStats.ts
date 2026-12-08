import { z } from 'zod'
import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'

export const DayStats = z.object({
  day: z.iso.date(),
  points: z.number(),
  kcal: z.number(),
  active_seconds: z.number(),
})
export type DayStats = z.infer<typeof DayStats>

export async function getDailyStats(): Promise<DayStats[]> {
  const response = await apiRequest(endpoints.dailyStats)
  return z.array(DayStats).parse(response)
}
