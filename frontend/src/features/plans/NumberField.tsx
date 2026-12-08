type Props = {
  label: string
  value: string
  onChange: (value: string) => void
  min: number
  max: number
  step?: number
  required?: boolean
  disabled?: boolean
}

export function NumberField({
  label,
  value,
  onChange,
  min,
  max,
  step = 1,
  required = false,
  disabled = false,
}: Props) {
  return (
    <label className="flex min-w-0 flex-1 flex-col gap-1 text-xs text-gray-600">
      {label}
      <input
        type="number"
        inputMode={step === 1 ? 'numeric' : 'decimal'}
        min={min}
        max={max}
        step={step}
        required={required}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        disabled={disabled}
        className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-base text-gray-900 shadow-sm disabled:opacity-60"
      />
    </label>
  )
}
