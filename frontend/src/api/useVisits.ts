import { useQuery } from '@tanstack/react-query'
import { listVisits } from './encounters'

/** 訪視區塊和量測區塊共用同一份資料 */
export function useVisits(patientId: string) {
  return useQuery({
    queryKey: ['visits', patientId],
    queryFn: ({ signal }) => listVisits(patientId, signal),
  })
}
