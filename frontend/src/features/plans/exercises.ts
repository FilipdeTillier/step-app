import { z } from 'zod'
import exercises from '@common/exercises.json'

export const Exercise = z.enum(exercises as [string, ...string[]])
export type Exercise = z.infer<typeof Exercise>

export const DEFAULT_EXERCISE: Exercise = Exercise.options[0]

const EXERCISE_LABELS: Record<Exercise, string> = {
  squat: 'Przysiad',
  bench_press: 'Wyciskanie na ławce',
  deadlift: 'Martwy ciąg',
  overhead_press: 'Wyciskanie nad głowę',
  barbell_row: 'Wiosłowanie sztangą',
  pull_up: 'Podciąganie',
  dip: 'Dipy',
  lunge: 'Wykroki',
  leg_press: 'Wypychanie nogami',
  biceps_curl: 'Uginanie na biceps',
}

export function exerciseLabel(exercise: Exercise): string {
  return EXERCISE_LABELS[exercise] ?? exercise
}
