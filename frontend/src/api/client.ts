import endpoints from '@common/endpoints.json'

export type Endpoint = (typeof endpoints)[keyof typeof endpoints]

// Prefiks, pod którym Vite proxuje requesty do backendu (patrz vite.config.ts).
const API_PREFIX = '/api'

// TODO: podpiąć prawdziwy token, gdy powstanie logowanie.
function getAuthToken(): string {
  return ''
}

export class ApiError extends Error {
  readonly status: number
  readonly detail: string | null

  constructor(status: number, message: string, detail: string | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

async function readErrorDetail(res: Response): Promise<string | null> {
  try {
    const body: unknown = await res.json()
    if (typeof body === 'object' && body !== null && 'detail' in body && typeof body.detail === 'string') {
      return body.detail
    }
  } catch {
    return null
  }
  return null
}

export async function apiRequest(endpoint: Endpoint, body?: unknown): Promise<unknown> {
  const res = await fetch(`${API_PREFIX}${endpoint.path}`, {
    method: endpoint.method,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${getAuthToken()}`,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  })

  if (!res.ok) {
    const detail = await readErrorDetail(res)
    throw new ApiError(res.status, `${endpoint.method} ${endpoint.path} → ${res.status}`, detail)
  }

  return res.status === 204 ? null : res.json()
}
