import { loadActor } from '../role/roles'

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

function describeError(detail: unknown): string | undefined {
  if (typeof detail === 'string') return detail
  // 欄位驗證失敗（422）時，detail 是陣列
  if (Array.isArray(detail)) {
    return detail.map((e: { loc: string[]; msg: string }) => `${e.loc.at(-1)}：${e.msg}`).join('；')
  }
  return undefined
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('X-Practitioner-Id', loadActor().practitionerId)
  if (init.body) headers.set('Content-Type', 'application/json')

  const res = await fetch(`/api${path}`, { ...init, headers })
  if (!res.ok) {
    // FastAPI 的錯誤格式是 { "detail": ... }
    const body = await res.json().catch(() => null)
    throw new ApiError(res.status, describeError(body?.detail) ?? res.statusText)
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T)
}
