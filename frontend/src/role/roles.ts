export type Role = 'admin' | 'doctor' | 'nurse'

export interface Actor {
  role: Role
  label: string
  /** 對應 HAPI 裡的 Practitioner id，由後端 seed 建立 */
  practitionerId: string
}

export const ACTORS: Actor[] = [
  { role: 'admin', label: '管理員', practitionerId: 'prac-admin-01' },
  { role: 'doctor', label: '醫師', practitionerId: 'prac-doctor-01' },
  { role: 'nurse', label: '護理師', practitionerId: 'prac-nurse-01' },
]

const STORAGE_KEY = 'hoso-care.practitionerId'

export function loadActor(): Actor {
  const id = localStorage.getItem(STORAGE_KEY)
  return ACTORS.find((a) => a.practitionerId === id) ?? ACTORS[2]
}

export function saveActor(actor: Actor): void {
  localStorage.setItem(STORAGE_KEY, actor.practitionerId)
}
