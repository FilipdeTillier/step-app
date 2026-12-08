import { categoryIcon } from './categories'
import type { WorkoutCategory } from './workout'

export function WorkoutIcon({ category, className }: { category: WorkoutCategory; className?: string }) {
  const icon = categoryIcon(category)
  return (
    <span role="img" aria-label={icon.label} title={icon.label} className={className}>
      {icon.emoji}
    </span>
  )
}
