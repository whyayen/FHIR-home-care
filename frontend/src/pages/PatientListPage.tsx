import { useQuery } from '@tanstack/react-query'
import type { SubmitEvent } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router'
import { GENDER_LABELS, PAGE_SIZE, searchPatients, type PatientSearch } from '../api/patients'
import { ErrorMessage } from '../components/ErrorMessage'
import { useRole } from '../role/context'

const INPUT_CLASS = 'w-full rounded-md border border-slate-300 bg-white px-3 py-1.5'

const FIELDS = [
  { key: 'mrn', label: '病歷號', type: 'text', placeholder: '完整病歷號' },
  { key: 'national_id', label: '身分證字號', type: 'text', placeholder: '完整身分證字號' },
  { key: 'name', label: '姓名', type: 'text', placeholder: '輸入姓名' },
  { key: 'birthdate', label: '出生日期', type: 'date', placeholder: undefined },
] as const

export function PatientListPage() {
  const { actor } = useRole()
  // 搜尋條件放在網址上，重新整理或按上一頁都能保留
  const [searchParams, setSearchParams] = useSearchParams()
  // 身分證字號是敏感資料，改放在 history state，不出現在網址列
  const location = useLocation()
  const nationalId = (location.state as { nationalId?: string } | null)?.nationalId ?? ''
  const search: PatientSearch = {
    mrn: searchParams.get('mrn') ?? '',
    national_id: nationalId,
    name: searchParams.get('name') ?? '',
    birthdate: searchParams.get('birthdate') ?? '',
  }
  const isFiltered = Object.values(search).some(Boolean)

  const { data, error, isPending, refetch } = useQuery({
    queryKey: ['patients', search],
    queryFn: ({ signal }) => searchPatients(search, signal),
  })

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const next = new URLSearchParams()
    for (const { key } of FIELDS) {
      const value = String(form.get(key) ?? '').trim()
      if (value && key !== 'national_id') next.set(key, value)
    }
    const nationalId = String(form.get('national_id') ?? '').trim()
    setSearchParams(next, { state: { nationalId } })
  }

  return (
    <>
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">病患清單</h1>
        {actor.role === 'admin' && (
          <Link to="/patients/new" className="rounded-md bg-slate-900 px-4 py-1.5 text-white">
            新增病患
          </Link>
        )}
      </div>

      {/* 搜尋條件改變時重建表單，讓欄位內容跟著同步 */}
      <form
        key={location.key}
        role="search"
        className="mt-4 grid items-end gap-3 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_1fr_1fr_auto]"
        onSubmit={handleSubmit}
      >
        {FIELDS.map(({ key, label, type, placeholder }) => (
          <label key={key} className="text-sm text-slate-600">
            {label}
            <input
              name={key}
              type={type}
              placeholder={placeholder}
              defaultValue={search[key]}
              className={`mt-1 text-base text-slate-900 ${INPUT_CLASS}`}
            />
          </label>
        ))}
        <div className="flex items-center gap-3">
          <button type="submit" className="rounded-md bg-slate-900 px-4 py-1.5 text-white">
            搜尋
          </button>
          {isFiltered && (
            <Link to="/" className="text-sm text-sky-700 underline">
              清除
            </Link>
          )}
        </div>
      </form>

      {isPending ? (
        <p className="mt-4 text-slate-600">載入中…</p>
      ) : error ? (
        <ErrorMessage error={error} onRetry={() => void refetch()} />
      ) : data.length === 0 ? (
        <p className="mt-4 text-slate-600">
          {isFiltered ? '找不到符合條件的病患。' : '目前沒有病患資料。'}
        </p>
      ) : (
        <>
          <div className="mt-4 overflow-x-auto rounded-md border border-slate-200 bg-white">
            <table className="w-full text-left whitespace-nowrap">
              <thead className="border-b border-slate-200 text-sm text-slate-600">
                <tr>
                  <th className="px-4 py-2 font-medium">病歷號</th>
                  <th className="px-4 py-2 font-medium">身分證字號</th>
                  <th className="px-4 py-2 font-medium">姓名</th>
                  <th className="px-4 py-2 font-medium">性別</th>
                  <th className="px-4 py-2 font-medium">出生日期</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.map((patient) => (
                  <tr key={patient.id}>
                    <td className="px-4 py-2">{patient.mrn ?? '—'}</td>
                    <td className="px-4 py-2">{patient.national_id ?? '—'}</td>
                    <td className="px-4 py-2">
                      <Link
                        to={`/patients/${patient.id}`}
                        className="font-medium text-sky-700 underline"
                      >
                        {patient.name || '（未填姓名）'}
                      </Link>
                    </td>
                    <td className="px-4 py-2">
                      {patient.gender ? GENDER_LABELS[patient.gender] : '—'}
                    </td>
                    <td className="px-4 py-2">{patient.birth_date ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {data.length === PAGE_SIZE && (
            <p className="mt-2 text-sm text-slate-600">
              僅顯示前 {PAGE_SIZE} 筆，請增加搜尋條件縮小範圍。
            </p>
          )}
        </>
      )}
    </>
  )
}
