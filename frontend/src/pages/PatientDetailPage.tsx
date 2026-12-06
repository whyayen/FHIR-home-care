import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router'
import { ApiError } from '../api/client'
import { GENDER_LABELS, getPatient } from '../api/patients'
import { EpisodesSection } from '../components/EpisodesSection'
import { ErrorMessage } from '../components/ErrorMessage'
import { VisitsSection } from '../components/VisitsSection'
import { VitalsSection } from '../components/VitalsSection'

export function PatientDetailPage() {
  const { patientId = '' } = useParams()

  const { data, error, isPending, refetch } = useQuery({
    queryKey: ['patient', patientId],
    queryFn: ({ signal }) => getPatient(patientId, signal),
  })

  return (
    <>
      <Link to="/" className="text-sm text-sky-700 underline">
        ← 回病患清單
      </Link>

      {isPending ? (
        <p className="mt-4 text-slate-600">載入中…</p>
      ) : error ? (
        error instanceof ApiError && error.status === 404 ? (
          <p className="mt-4 text-slate-600">找不到這位病患。</p>
        ) : (
          <ErrorMessage error={error} onRetry={() => void refetch()} />
        )
      ) : (
        <>
          <div className="mt-3 flex items-center justify-between gap-3">
            <h1 className="text-xl font-semibold">{data.name || '（未填姓名）'}</h1>
            <Link
              to={`/patients/${data.id}/edit`}
              className="rounded-md border border-slate-300 bg-white px-4 py-1.5"
            >
              編輯
            </Link>
          </div>
          <dl className="mt-4 grid grid-cols-[auto_1fr] gap-x-6 gap-y-2 rounded-md border border-slate-200 bg-white p-4">
            <dt className="text-slate-600">病歷號</dt>
            <dd>{data.mrn ?? '—'}</dd>
            <dt className="text-slate-600">身分證字號</dt>
            <dd>{data.national_id ?? '—'}</dd>
            <dt className="text-slate-600">性別</dt>
            <dd>{data.gender ? GENDER_LABELS[data.gender] : '—'}</dd>
            <dt className="text-slate-600">出生日期</dt>
            <dd>{data.birth_date ?? '—'}</dd>
            <dt className="text-slate-600">FHIR id</dt>
            <dd>Patient/{data.id}</dd>
          </dl>
          <EpisodesSection patientId={data.id} />
          <VisitsSection patientId={data.id} />
          <VitalsSection patientId={data.id} />
        </>
      )}
    </>
  )
}
