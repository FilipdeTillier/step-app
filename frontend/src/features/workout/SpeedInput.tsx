type Props = {
  value: string
  onChange: (value: string) => void
  disabled?: boolean
}

export function SpeedInput({ value, onChange, disabled = false }: Props) {
  return (
    <label className="flex w-72 flex-col items-center gap-1 text-sm text-gray-600">
      Prędkość (km/h, opcjonalnie)
      <input
        type="number"
        inputMode="decimal"
        min={0.1}
        max={80}
        step={0.1}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        disabled={disabled}
        placeholder="np. 10"
        className="w-full rounded-lg border border-gray-300 bg-white px-4 py-2 text-lg text-gray-900 shadow-sm disabled:opacity-60"
      />
    </label>
  )
}
