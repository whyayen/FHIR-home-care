import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router'
import { ApiError } from '../api/client'
import { getPatient, updatePatient, type Patient, type PatientUpdate } from '../api/patients'
import { ErrorMessage } from '../components/ErrorMessage'
import { PatientForm } from '../components/PatientForm'

export function PatientEditPage() {
  const { patientId = '' } = useParams()

  // 表單內容和版本號必須來自同一次讀取，所以不用詳細頁的快取，
  // 編輯中也不在背景更新，否則舊的表單內容會配上新的版本號，蓋掉別人的修改
  const { data, error, isPending, refetch } = useQuery({
    queryKey: ['patient-edit', patientId],
    queryFn: ({ signal }) => getPatient(patientId, signal),
    staleTime: Infinity,
    gcTime: 0,
  })

  return (
    <>
      <Link to={`/patients/${patientId}`} className="text-sm text-sky-700 underline">
        ← 回病患資料
      </Link>
      <h1 className="mt-3 text-xl font-semibold">編輯病患</h1>

      {isPending ? (
        <p className="mt-4 text-slate-600">載入中…</p>
      ) : error ? (
        <ErrorMessage error={error} onRetry={() => void refetch()} />
      ) : (
        // 版本改變時重建表單，欄位內容跟著更新
        <EditForm key={`${data.id}-${data.version}`} patient={data} onReload={() => void refetch()} />
      )}
    </>
  )
}

function EditForm({ patient, onReload }: { patient: Patient; onReload: () => void }) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const mutation = useMutation({
    mutationFn: (input: PatientUpdate) => updatePatient(patient.id, patient.version, input),
    onSuccess: async (updated) => {
      queryClient.setQueryData(['patient', updated.id], updated)
      await queryClient.invalidateQueries({ queryKey: ['patients'] })
      await navigate(`/patients/${updated.id}`)
    },
  })
  const isStale = mutation.error instanceof ApiError && mutation.error.status === 412

  return (
    <PatientForm
      patient={patient}
      submitLabel="儲存"
      isPending={mutation.isPending}
      error={
        mutation.error && (
          <div role="alert" className="rounded-md bg-red-50 p-3 text-red-800">
            <p>儲存失敗：{mutation.error.message}</p>
            {isStale && (
              <button type="button" className="mt-2 text-sm font-medium underline" onClick={onReload}>
                放棄目前的修改，載入最新資料
              </button>
            )}
          </div>
        )
      }
      onSubmit={({ national_id, name, gender, birth_date }) =>
        mutation.mutate({ national_id, name, gender, birth_date })
      }
    />
  )
}
