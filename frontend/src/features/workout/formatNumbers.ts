export function formatNumber(value: number): string {
  return value.toLocaleString('pl', { maximumFractionDigits: 2 })
}

export function formatDifference(current: number, previous: number, unit: string): string {
  const difference = Math.round((current - previous) * 100) / 100
  if (difference === 0) return 'bez zmian'
  const sign = difference > 0 ? '+' : '−'
  return `${sign}${formatNumber(Math.abs(difference))} ${unit}`
}
