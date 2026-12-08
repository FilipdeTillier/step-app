import { z } from 'zod'
import endpoints from '@common/endpoints.json'
import { apiRequest } from '../../api/client'

export const PASSWORD_MIN_LENGTH = 15
export const PASSWORD_MAX_LENGTH = 128

export function passwordLength(password: string): number {
  return [...password.normalize('NFKC')].length
}

export const RegisterUserRequest = z.object({
  email: z.email(),
  password: z
    .string()
    .refine((password) => passwordLength(password) >= PASSWORD_MIN_LENGTH)
    .refine((password) => passwordLength(password) <= PASSWORD_MAX_LENGTH),
})
export type RegisterUserRequest = z.infer<typeof RegisterUserRequest>

export const RegisteredUser = z.object({
  email: z.email(),
})
export type RegisteredUser = z.infer<typeof RegisteredUser>

export async function registerUser(input: RegisterUserRequest): Promise<RegisteredUser> {
  const body = RegisterUserRequest.parse(input)
  const response = await apiRequest(endpoints.registerUser, body)
  return RegisteredUser.parse(response)
}
