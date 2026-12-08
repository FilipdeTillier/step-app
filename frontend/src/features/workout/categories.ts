import type { WorkoutCategory } from './workout'

export const CATEGORY_ICONS: Record<WorkoutCategory, { emoji: string; label: string }> = {
  walk: { emoji: '🚶', label: 'Spacer' },
  run: { emoji: '🏃', label: 'Bieg' },
  bike: { emoji: '🚴', label: 'Rower' },
  gym: { emoji: '🏋️', label: 'Siłownia' },
}

export const CATEGORIES_WITH_SPEED: readonly WorkoutCategory[] = ['walk', 'run', 'bike']

export function supportsSpeed(category: WorkoutCategory): boolean {
  return CATEGORIES_WITH_SPEED.includes(category)
}

export function supportsPlan(category: WorkoutCategory): boolean {
  return category === 'gym'
}

export const FALLBACK_ICON = { emoji: '🏅', label: 'Trening' }

export function categoryIcon(category: WorkoutCategory): { emoji: string; label: string } {
  return CATEGORY_ICONS[category] ?? FALLBACK_ICON
}
