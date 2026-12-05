import { api } from './client'

export type Gender = 'male' | 'female' | 'other' | 'unknown'

/** 對應後端的 PatientOut */
export interface Patient {
  id: string
  mrn: string | null
  national_id: string | null
  name: string
  gender: Gender | null
  birth_date: string | null
  /** 更新時放在 If-Match，用來發現別人是否已經改過 */
  version: string
}

export const GENDER_LABELS: Record<Gender, string> = {
  male: '男',
  female: '女',
  other: '其他',
  unknown: '不詳',
}

/** 後端 limit 的預設值，目前還不支援分頁 */
export const PAGE_SIZE = 20

/** 欄位名稱就是後端的 query parameter，空字串代表不篩選 */
export interface PatientSearch {
  mrn: string
  national_id: string
  name: string
  birthdate: string
}

export function searchPatients(search: PatientSearch, signal?: AbortSignal) {
  const params = new URLSearchParams({ limit: String(PAGE_SIZE) })
  for (const [key, value] of Object.entries(search)) {
    if (value) params.set(key, value)
  }
  return api<Patient[]>(`/patients?${params}`, { signal })
}

/** 對應後端的 PatientUpdate */
export interface PatientUpdate {
  national_id: string | null
  name: string
  gender: Gender
  birth_date: string
}

/** 對應後端的 PatientCreate */
export interface PatientCreate extends PatientUpdate {
  mrn: string
}

export function createPatient(input: PatientCreate) {
  return api<Patient>('/patients', { method: 'POST', body: JSON.stringify(input) })
}

export function getPatient(id: string, signal?: AbortSignal) {
  return api<Patient>(`/patients/${encodeURIComponent(id)}`, { signal })
}

export function updatePatient(id: string, version: string, input: PatientUpdate) {
  return api<Patient>(`/patients/${encodeURIComponent(id)}`, {
    method: 'PUT',
    headers: { 'If-Match': `W/"${version}"` },
    body: JSON.stringify(input),
  })
}
