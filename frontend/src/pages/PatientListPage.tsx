import { useQuery } from '@tanstack/react-query'
import type { SubmitEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import { GENDER_LABELS, PAGE_SIZE, searchPatients } from '../api/patients'
import { ErrorMessage } from '../components/ErrorMessage'

export function PatientListPage() {
  // 搜尋條件放在網址上，重新整理或按上一頁都能保留
  const [searchParams, setSearchParams] = useSearchParams()
  const name = searchParams.get('name') ?? ''

  const { data, error, isPending, refetch } = useQuery({
    queryKey: ['patients', { name }],
    queryFn: ({ signal }) => searchPatients(name, signal),
  })

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = String(new FormData(event.currentTarget).get('name') ?? '').trim()
    setSearchParams(value ? { name: value } : {})
  }

  return (
    <>
      <h1 className="text-xl font-semibold">病患清單</h1>

      <form role="search" className="mt-4 flex gap-2" onSubmit={handleSubmit}>
        <input
          key={name}
          name="name"
          type="search"
          aria-label="姓名"
          placeholder="輸入姓名"
          defaultValue={name}
          className="w-full max-w-xs rounded-md border border-slate-300 bg-white px-3 py-1.5"
        />
        <button type="submit" className="rounded-md bg-slate-900 px-4 py-1.5 text-white">
          搜尋
        </button>
      </form>

      {isPending ? (
        <p className="mt-4 text-slate-600">載入中…</p>
      ) : error ? (
        <ErrorMessage error={error} onRetry={() => void refetch()} />
      ) : data.length === 0 ? (
        <p className="mt-4 text-slate-600">
          {name ? `找不到姓名符合「${name}」的病患。` : '目前沒有病患資料。'}
        </p>
      ) : (
        <>
          <div className="mt-4 overflow-x-auto rounded-md border border-slate-200 bg-white">
            <table className="w-full text-left whitespace-nowrap">
              <thead className="border-b border-slate-200 text-sm text-slate-600">
                <tr>
                  <th className="px-4 py-2 font-medium">病歷號</th>
                  <th className="px-4 py-2 font-medium">姓名</th>
                  <th className="px-4 py-2 font-medium">性別</th>
                  <th className="px-4 py-2 font-medium">出生日期</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.map((patient) => (
                  <tr key={patient.id}>
                    <td className="px-4 py-2">{patient.mrn ?? '—'}</td>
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
              僅顯示前 {PAGE_SIZE} 筆，請輸入姓名縮小範圍。
            </p>
          )}
        </>
      )}
    </>
  )
}
