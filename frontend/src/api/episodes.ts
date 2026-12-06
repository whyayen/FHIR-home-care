import { api } from './client'

/** 對應後端的 EpisodeOut：一次收案 */
export interface Episode {
  id: string
  status: string
  start: string | null
  end: string | null
  diagnosis_code: string | null
  diagnosis_name: string | null
  practitioner_id: string | null
  version: string
}

/** 對應後端的 EpisodeCreate */
export interface EpisodeCreate {
  request_id: string
  start: string
  diagnosis_code: string
  diagnosis_name: string
}

export const EPISODE_STATUS_LABELS: Record<string, string> = {
  active: '收案中',
  finished: '已結案',
}

/** 輸入診斷碼時的建議清單，也可以填清單以外的代碼 */
export const COMMON_DIAGNOSES = [
  { code: 'J18.9', name: '肺炎' },
  { code: 'N39.0', name: '泌尿道感染' },
  { code: 'L03.90', name: '蜂窩組織炎' },
  { code: 'I50.9', name: '心衰竭' },
  { code: 'I63.9', name: '腦梗塞' },
  { code: 'E11.9', name: '第二型糖尿病' },
]

const path = (patientId: string) => `/patients/${encodeURIComponent(patientId)}/episodes`

export function listEpisodes(patientId: string, signal?: AbortSignal) {
  return api<Episode[]>(path(patientId), { signal })
}

export function createEpisode(patientId: string, input: EpisodeCreate) {
  return api<Episode>(path(patientId), { method: 'POST', body: JSON.stringify(input) })
}

export function finishEpisode(patientId: string, episode: Episode) {
  return api<Episode>(`${path(patientId)}/${encodeURIComponent(episode.id)}`, {
    method: 'PATCH',
    headers: { 'If-Match': `W/"${episode.version}"` },
    body: JSON.stringify({ status: 'finished' }),
  })
}
