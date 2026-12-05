import { api } from './client'

/** 對應後端的 EncounterOut */
export interface Visit {
  id: string
  status: string
  start: string | null
  end: string | null
  reason: string | null
  practitioner_id: string | null
  version: string
}

/** 對應後端的 EncounterCreate */
export interface VisitCreate {
  request_id: string
  scheduled: string
  reason: string
}

export type VisitAction = 'in-progress' | 'finished' | 'cancelled'

export const VISIT_STATUS_LABELS: Record<string, string> = {
  planned: '已排定',
  'in-progress': '進行中',
  finished: '已完成',
  cancelled: '已取消',
}

const path = (patientId: string) => `/patients/${encodeURIComponent(patientId)}/encounters`

export function listVisits(patientId: string, signal?: AbortSignal) {
  return api<Visit[]>(path(patientId), { signal })
}

export function createVisit(patientId: string, input: VisitCreate) {
  return api<Visit>(path(patientId), { method: 'POST', body: JSON.stringify(input) })
}

export function updateVisitStatus(patientId: string, visit: Visit, status: VisitAction) {
  return api<Visit>(`${path(patientId)}/${encodeURIComponent(visit.id)}`, {
    method: 'PATCH',
    headers: { 'If-Match': `W/"${visit.version}"` },
    body: JSON.stringify({ status }),
  })
}
