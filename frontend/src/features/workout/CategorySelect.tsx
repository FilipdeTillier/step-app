import { categoryIcon } from './categories'
import { WorkoutCategory } from './workout'

type Props = {
  value: WorkoutCategory
  onChange: (category: WorkoutCategory) => void
  disabled?: boolean
}

export function CategorySelect({ value, onChange, disabled = false }: Props) {
  return (
    <label className="flex w-72 flex-col items-center gap-1 text-sm text-gray-600">
      Aktywność
      <select
        value={value}
        onChange={(event) => onChange(WorkoutCategory.parse(event.target.value))}
        disabled={disabled}
        className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2 text-lg text-gray-900 shadow-sm disabled:opacity-60"
      >
        {WorkoutCategory.options.map((category) => {
          const icon = categoryIcon(category)
          return (
            <option key={category} value={category}>
              {icon.emoji} {icon.label}
            </option>
          )
        })}
      </select>
    </label>
  )
}
