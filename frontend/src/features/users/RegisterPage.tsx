import { type FormEvent, useState } from 'react'
import { ZodError } from 'zod'
import { ApiError } from '../../api/client'
import { PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH, passwordLength, registerUser } from './registerUser'

type Status =
  | { kind: 'idle' }
  | { kind: 'submitting' }
  | { kind: 'success'; email: string }
  | { kind: 'error'; message: string }

const INPUT_CLASS =
  'w-full rounded-lg border border-gray-300 bg-white px-4 py-2 text-lg text-gray-900 shadow-sm disabled:opacity-60'

function errorMessage(err: unknown): string {
  if (err instanceof ApiError && err.status === 409) return 'Konto z tym adresem email już istnieje'
  if (err instanceof ApiError && err.status === 422) return err.detail ?? 'Niepoprawne dane rejestracji'
  if (err instanceof ZodError) return 'Sprawdź adres email i długość hasła'
  if (err instanceof ApiError) return 'Nie udało się założyć konta. Spróbuj ponownie później'
  if (err instanceof Error) return err.message
  return 'Nieznany błąd'
}

export function RegisterPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [status, setStatus] = useState<Status>({ kind: 'idle' })

  const length = passwordLength(password)
  const lengthOk = length >= PASSWORD_MIN_LENGTH && length <= PASSWORD_MAX_LENGTH
  const submitting = status.kind === 'submitting'

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setStatus({ kind: 'submitting' })
    try {
      const user = await registerUser({ email: email.trim(), password })
      setPassword('')
      setEmail('')
      setStatus({ kind: 'success', email: user.email })
    } catch (err) {
      setStatus({ kind: 'error', message: errorMessage(err) })
    }
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 bg-gray-50">
      <h1 className="text-3xl font-bold text-gray-900">Załóż konto</h1>
      <form onSubmit={handleSubmit} className="flex w-72 flex-col items-center gap-4" noValidate>
        <label className="flex w-full flex-col items-center gap-1 text-sm text-gray-600">
          Email
          <input
            type="email"
            name="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            disabled={submitting}
            placeholder="jan@example.com"
            className={INPUT_CLASS}
          />
        </label>
        <label className="flex w-full flex-col items-center gap-1 text-sm text-gray-600">
          Hasło
          <div className="flex w-full gap-2">
            <input
              type={showPassword ? 'text' : 'password'}
              name="password"
              autoComplete="new-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              disabled={submitting}
              aria-describedby="password-hint"
              className={INPUT_CLASS}
            />
            <button
              type="button"
              onClick={() => setShowPassword((shown) => !shown)}
              aria-pressed={showPassword}
              className="rounded-lg border border-gray-300 bg-white px-3 text-sm text-gray-600 shadow-sm hover:bg-gray-100"
            >
              {showPassword ? 'Ukryj' : 'Pokaż'}
            </button>
          </div>
          <span id="password-hint" className={lengthOk || length === 0 ? 'text-gray-500' : 'text-red-600'}>
            {length}/{PASSWORD_MIN_LENGTH}+ znaków. Najlepiej kilka słów, np. zdanie, które łatwo zapamiętasz
          </span>
        </label>
        <button
          type="submit"
          disabled={submitting || !lengthOk || email.trim() === ''}
          className="rounded-full bg-green-600 px-12 py-4 text-2xl font-bold text-white shadow-lg transition hover:bg-green-700 active:scale-95 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting ? 'Zakładam…' : 'Załóż konto'}
        </button>
      </form>
      {status.kind === 'success' && <p className="text-green-700">Konto dla {status.email} zostało utworzone</p>}
      {status.kind === 'error' && (
        <p role="alert" className="text-red-600">
          {status.message}
        </p>
      )}
    </main>
  )
}
