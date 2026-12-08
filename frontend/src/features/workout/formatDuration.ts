function pad(value: number, length: number): string {
  return String(value).padStart(length, '0')
}

export function formatDuration(totalMs: number): string {
  const ms = Math.max(0, Math.floor(totalMs))
  const hours = Math.floor(ms / 3_600_000)
  const minutes = Math.floor(ms / 60_000) % 60
  const seconds = Math.floor(ms / 1000) % 60
  const millis = ms % 1000
  return `${pad(hours, 2)}.${pad(minutes, 2)}.${pad(seconds, 2)}.${pad(millis, 3)}`
}
