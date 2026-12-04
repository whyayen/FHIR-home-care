import { api } from './client'

export type Gender = 'male' | 'female' | 'other' | 'unknown'

/** 對應後端的 PatientOut */
export interface Patient {
  id: string
  mrn: string | null
  name: string
  gender: Gender | null
  birth_date: string | null
}

export const GENDER_LABELS: Record<Gender, string> = {
  male: '男',
  female: '女',
  other: '其他',
  unknown: '不詳',
}

/** 後端 limit 的預設值，目前還不支援分頁 */
export const PAGE_SIZE = 20

export function searchPatients(name: string, signal?: AbortSignal) {
  const params = new URLSearchParams({ limit: String(PAGE_SIZE) })
  if (name) params.set('name', name)
  return api<Patient[]>(`/patients?${params}`, { signal })
}

export function getPatient(id: string, signal?: AbortSignal) {
  return api<Patient>(`/patients/${encodeURIComponent(id)}`, { signal })
}
