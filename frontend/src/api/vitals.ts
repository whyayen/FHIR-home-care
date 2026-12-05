import { api } from './client'

export type VitalKind = 'heart_rate' | 'blood_pressure' | 'temperature' | 'spo2'

/** 對應後端的 ObservationOut */
export interface VitalRecord {
  id: string
  kind: VitalKind
  effective: string
  unit: string
  value: number | null
  systolic: number | null
  diastolic: number | null
  performer_id: string | null
}

/** 對應後端的 VitalsCreate */
export interface VitalsCreate {
  request_id: string
  effective: string
  heart_rate: number | null
  systolic: number | null
  diastolic: number | null
  temperature: number | null
  spo2: number | null
}

export const VITAL_LABELS: Record<VitalKind, string> = {
  blood_pressure: '血壓',
  heart_rate: '心率',
  temperature: '體溫',
  spo2: '血氧',
}

/** 一次最多取回的筆數 */
export const VITALS_LIMIT = 200

const path = (patientId: string) => `/patients/${encodeURIComponent(patientId)}/observations`

export function listVitals(patientId: string, signal?: AbortSignal) {
  return api<VitalRecord[]>(`${path(patientId)}?limit=${VITALS_LIMIT}`, { signal })
}

export function createVitals(patientId: string, input: VitalsCreate) {
  return api<VitalRecord[]>(path(patientId), { method: 'POST', body: JSON.stringify(input) })
}

export function formatTime(iso: string): string {
  return new Date(iso).toLocaleString('zh-TW', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}
