import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { EPISODE_STATUS_LABELS, finishEpisode, listEpisodes, type Episode } from '../api/episodes'
import { useRole } from '../role/context'
import { ACTORS } from '../role/roles'
import { ErrorMessage } from './ErrorMessage'
import { EpisodeForm } from './EpisodeForm'

export function EpisodesSection({ patientId }: { patientId: string }) {
  const { actor } = useRole()
  const canView = actor.role === 'doctor' || actor.role === 'nurse'

  return (
    <section className="mt-8">
      <h2 className="mb-3 text-lg font-semibold">收案</h2>
      {canView ? (
        // 換病患時重建，避免帶到上一位的輸入內容和錯誤訊息
        <div key={patientId} className="grid gap-4">
          <Episodes patientId={patientId} canManage={actor.role === 'doctor'} />
        </div>
      ) : (
        <p className="text-slate-600">收案資料只開放醫師和護理師查看。</p>
      )}
    </section>
  )
}

function Episodes({ patientId, canManage }: { patientId: string; canManage: boolean }) {
  const queryClient = useQueryClient()
  const { data, error, isPending, refetch } = useQuery({
    queryKey: ['episodes', patientId],
    queryFn: ({ signal }) => listEpisodes(patientId, signal),
  })

  const mutation = useMutation({
    mutationFn: (episode: Episode) => finishEpisode(patientId, episode),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['episodes', patientId] }),
  })

  if (isPending) return <p className="text-slate-600">載入中…</p>
  if (error) return <ErrorMessage error={error} onRetry={() => void refetch()} />

  const hasActive = data.some((e) => e.status === 'active')

  function handleFinish(episode: Episode) {
    // 結案後無法復原
    if (window.confirm('確定要結案嗎？')) mutation.mutate(episode)
  }

  return (
    <>
      {canManage && !hasActive && <EpisodeForm patientId={patientId} />}
      {mutation.error && (
        <p role="alert" className="rounded-md bg-red-50 p-3 text-red-800">
          結案失敗：{mutation.error.message}
        </p>
      )}
      {data.length === 0 ? (
        <p className="text-slate-600">尚未收案。</p>
      ) : (
        <div className="max-h-80 overflow-auto rounded-md border border-slate-200 bg-white">
          <table className="w-full text-left whitespace-nowrap">
            <thead className="sticky top-0 border-b border-slate-200 bg-white text-sm text-slate-600">
              <tr>
                <th className="px-4 py-2 font-medium">收案期間</th>
                <th className="px-4 py-2 font-medium">狀態</th>
                <th className="px-4 py-2 font-medium">診斷</th>
                <th className="px-4 py-2 font-medium">收案者</th>
                <th className="px-4 py-2 font-medium">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.map((episode) => (
                <tr key={episode.id}>
                  <td className="px-4 py-2">
                    {episode.start ?? '—'}
                    {episode.end && ` – ${episode.end}`}
                  </td>
                  <td className="px-4 py-2">
                    {EPISODE_STATUS_LABELS[episode.status] ?? episode.status}
                  </td>
                  <td className="px-4 py-2 whitespace-normal">
                    {episode.diagnosis_name ?? '—'}
                    {episode.diagnosis_code && `（${episode.diagnosis_code}）`}
                  </td>
                  <td className="px-4 py-2">
                    {ACTORS.find((a) => a.practitionerId === episode.practitioner_id)?.label ?? '—'}
                  </td>
                  <td className="px-4 py-2">
                    {episode.status === 'active' && canManage && (
                      <button
                        type="button"
                        className="rounded-md border border-slate-300 bg-white px-3 py-1 text-sm disabled:opacity-50"
                        disabled={mutation.isPending}
                        onClick={() => handleFinish(episode)}
                      >
                        結案
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
