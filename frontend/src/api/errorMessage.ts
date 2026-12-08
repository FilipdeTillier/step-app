import { ZodError } from 'zod'
import { ApiError } from './client'

const STATUSES_WITH_DETAIL = [404, 409, 422]

export function errorMessage(err: unknown, invalidDataMessage: string): string {
  if (err instanceof ZodError) return invalidDataMessage
  if (err instanceof ApiError) {
    if (STATUSES_WITH_DETAIL.includes(err.status) && err.detail !== null) return err.detail
    if (err.status === 422) return invalidDataMessage
    return 'Coś poszło nie tak. Spróbuj ponownie później'
  }
  if (err instanceof Error) return err.message
  return 'Nieznany błąd'
}
