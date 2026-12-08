import type { PlanExercise } from './plan'

export function formatTarget({ target_sets, target_reps, target_weight_kg }: PlanExercise): string {
  const target = `${target_sets} × ${target_reps}`
  return target_weight_kg === null ? target : `${target} @ ${target_weight_kg.toLocaleString('pl')} kg`
}
