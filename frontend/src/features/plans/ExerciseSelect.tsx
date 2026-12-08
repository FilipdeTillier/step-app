import { Exercise, exerciseLabel } from './exercises'

type Props = {
  value: Exercise
  onChange: (exercise: Exercise) => void
  disabled?: boolean
}

export function ExerciseSelect({ value, onChange, disabled = false }: Props) {
  return (
    <select
      aria-label="Ćwiczenie"
      value={value}
      onChange={(event) => onChange(Exercise.parse(event.target.value))}
      disabled={disabled}
      className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-gray-900 shadow-sm disabled:opacity-60"
    >
      {Exercise.options.map((exercise) => (
        <option key={exercise} value={exercise}>
          {exerciseLabel(exercise)}
        </option>
      ))}
    </select>
  )
}
