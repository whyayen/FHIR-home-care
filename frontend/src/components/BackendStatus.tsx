import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'

export function BackendStatus() {
  const { isSuccess, isPending } = useQuery({
    queryKey: ['health'],
    queryFn: () => api<unknown>('/health'),
    refetchInterval: 5000,
    retry: false,
  })
  const text = isPending ? '連線中' : isSuccess ? '後端正常' : '後端未連線'
  const color = isSuccess ? 'bg-emerald-500' : 'bg-slate-400'

  return (
    <span className="flex items-center gap-1.5 text-sm text-slate-600">
      <span className={`size-2 rounded-full ${color}`} />
      {text}
    </span>
  )
}
