import { useQuery } from '@tanstack/react-query'
import { useVisits } from '../api/useVisits'
import { listVitals, VITAL_LABELS, VITALS_LIMIT, type VitalKind } from '../api/vitals'
import { useRole } from '../role/context'
import { ACTORS } from '../role/roles'
import { formatTime } from '../time'
import { ErrorMessage } from './ErrorMessage'
import { VitalsChart } from './VitalsChart'
import { VitalsForm } from './VitalsForm'

const KINDS = Object.keys(VITAL_LABELS) as VitalKind[]

export function VitalsSection({ patientId }: { patientId: string }) {
  const { actor } = useRole()
  const canView = actor.role === 'doctor' || actor.role === 'nurse'

  return (
    <section className="mt-8">
      <h2 className="mb-3 text-lg font-semibold">生命徵象</h2>
      {canView ? (
        // 換病患時重建表單，避免帶到上一位的輸入內容
        <div key={patientId} className="grid gap-4">
          <ActiveVisitForm patientId={patientId} />
          <VitalsHistory patientId={patientId} />
        </div>
      ) : (
        <p className="text-slate-600">臨床資料只開放醫師和護理師查看。</p>
      )}
    </section>
  )
}

function ActiveVisitForm({ patientId }: { patientId: string }) {
  const { data, error, refetch } = useVisits(patientId)

  return (
    <>
      {error && <ErrorMessage error={error} onRetry={() => void refetch()} />}
      <VitalsForm
        patientId={patientId}
        activeVisit={data?.find((v) => v.status === 'in-progress')}
        disabled={!data}
      />
    </>
  )
}

function VitalsHistory({ patientId }: { patientId: string }) {
  const visits = useVisits(patientId).data
  const { data, error, isPending, refetch } = useQuery({
    queryKey: ['vitals', patientId],
    queryFn: ({ signal }) => listVitals(patientId, signal),
  })

  if (isPending) return <p className="text-slate-600">載入中…</p>
  if (error) return <ErrorMessage error={error} onRetry={() => void refetch()} />
  if (data.length === 0) return <p className="text-slate-600">還沒有量測紀錄。</p>

  return (
    <>
      <div className="grid gap-3 md:grid-cols-2">
        {KINDS.map((kind) => {
          const records = data.filter((r) => r.kind === kind)
          return records.length > 0 && <VitalsChart key={kind} kind={kind} records={records} />
        })}
      </div>

      <div className="max-h-80 overflow-auto rounded-md border border-slate-200 bg-white">
        <table className="w-full text-left whitespace-nowrap">
          <thead className="sticky top-0 border-b border-slate-200 bg-white text-sm text-slate-600">
            <tr>
              <th className="px-4 py-2 font-medium">時間</th>
              <th className="px-4 py-2 font-medium">項目</th>
              <th className="px-4 py-2 font-medium">數值</th>
              <th className="px-4 py-2 font-medium">量測者</th>
              <th className="px-4 py-2 font-medium">訪視</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.map((r) => (
              <tr key={r.id}>
                <td className="px-4 py-2">{formatTime(r.effective)}</td>
                <td className="px-4 py-2">{VITAL_LABELS[r.kind]}</td>
                <td className="px-4 py-2">
                  {r.kind === 'blood_pressure' ? `${r.systolic}/${r.diastolic}` : r.value} {r.unit}
                </td>
                <td className="px-4 py-2">
                  {ACTORS.find((a) => a.practitionerId === r.performer_id)?.label ?? '—'}
                </td>
                <td className="px-4 py-2">
                  {visits?.find((v) => v.id === r.encounter_id)?.reason ?? '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {data.length === VITALS_LIMIT && (
        <p className="text-sm text-slate-600">僅顯示最近 {VITALS_LIMIT} 筆。</p>
      )}
    </>
  )
}
