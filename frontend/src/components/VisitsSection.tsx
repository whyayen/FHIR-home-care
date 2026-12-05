import { useMutation, useQueryClient } from '@tanstack/react-query'
import {
  updateVisitStatus,
  VISIT_STATUS_LABELS,
  type Visit,
  type VisitAction,
} from '../api/encounters'
import { useVisits } from '../api/useVisits'
import { useRole } from '../role/context'
import { ACTORS } from '../role/roles'
import { formatTime } from '../time'
import { ErrorMessage } from './ErrorMessage'
import { VisitForm } from './VisitForm'

const ACTION_CLASS =
  'rounded-md border border-slate-300 bg-white px-3 py-1 text-sm disabled:opacity-50'

export function VisitsSection({ patientId }: { patientId: string }) {
  return (
    <section className="mt-8">
      <h2 className="mb-3 text-lg font-semibold">居家訪視</h2>
      {/* 換病患時重建，避免帶到上一位的輸入內容和錯誤訊息 */}
      <div key={patientId} className="grid gap-4">
        <VisitForm patientId={patientId} />
        <VisitList patientId={patientId} />
      </div>
    </section>
  )
}

function VisitList({ patientId }: { patientId: string }) {
  const { actor } = useRole()
  const canPerform = actor.role !== 'admin'
  const queryClient = useQueryClient()
  const { data, error, isPending, refetch } = useVisits(patientId)

  const mutation = useMutation({
    mutationFn: ({ visit, action }: { visit: Visit; action: VisitAction }) =>
      updateVisitStatus(patientId, visit, action),
    // 失敗時多半是別人改過了，一樣重新載入
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['visits', patientId] }),
  })

  if (isPending) return <p className="text-slate-600">載入中…</p>
  if (error) return <ErrorMessage error={error} onRetry={() => void refetch()} />
  if (data.length === 0) return <p className="text-slate-600">還沒有訪視紀錄。</p>

  const button = (visit: Visit, action: VisitAction, label: string) => (
    <button
      type="button"
      className={ACTION_CLASS}
      disabled={mutation.isPending}
      onClick={() => mutation.mutate({ visit, action })}
    >
      {label}
    </button>
  )

  return (
    <>
      {mutation.error && (
        <p role="alert" className="rounded-md bg-red-50 p-3 text-red-800">
          操作失敗：{mutation.error.message}
        </p>
      )}
      <div className="max-h-80 overflow-auto rounded-md border border-slate-200 bg-white">
        <table className="w-full text-left whitespace-nowrap">
          <thead className="sticky top-0 border-b border-slate-200 bg-white text-sm text-slate-600">
            <tr>
              <th className="px-4 py-2 font-medium">時間</th>
              <th className="px-4 py-2 font-medium">狀態</th>
              <th className="px-4 py-2 font-medium">原因</th>
              <th className="px-4 py-2 font-medium">訪視者</th>
              <th className="px-4 py-2 font-medium">操作</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.map((visit) => (
              <tr key={visit.id}>
                <td className="px-4 py-2">
                  {visit.start ? formatTime(visit.start) : '—'}
                  {visit.end && ` – ${formatTime(visit.end)}`}
                </td>
                <td className="px-4 py-2">{VISIT_STATUS_LABELS[visit.status] ?? visit.status}</td>
                <td className="px-4 py-2 whitespace-normal">{visit.reason ?? '—'}</td>
                <td className="px-4 py-2">
                  {ACTORS.find((a) => a.practitionerId === visit.practitioner_id)?.label ?? '—'}
                </td>
                <td className="flex gap-2 px-4 py-2">
                  {visit.status === 'planned' && (
                    <>
                      {canPerform && button(visit, 'in-progress', '開始')}
                      {button(visit, 'cancelled', '取消')}
                    </>
                  )}
                  {visit.status === 'in-progress' && canPerform && button(visit, 'finished', '結束')}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
