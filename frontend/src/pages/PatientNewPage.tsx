import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { SubmitEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { createPatient, GENDER_LABELS, type Gender, type PatientCreate } from '../api/patients'
import { useRole } from '../role/context'

const INPUT_CLASS =
  'mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-base text-slate-900'

// sv-SE 的日期格式剛好是 YYYY-MM-DD，且使用本地時區
const TODAY = new Date().toLocaleDateString('sv-SE')

export function PatientNewPage() {
  const { actor } = useRole()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const mutation = useMutation({
    mutationFn: createPatient,
    onSuccess: async (patient) => {
      await queryClient.invalidateQueries({ queryKey: ['patients'] })
      await navigate(`/patients/${patient.id}`)
    },
  })

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const text = (key: string) => String(form.get(key) ?? '').trim()

    const input: PatientCreate = {
      mrn: text('mrn'),
      national_id: text('national_id') || null,
      name: text('name'),
      gender: text('gender') as Gender,
      birth_date: text('birth_date'),
    }
    mutation.mutate(input)
  }

  // 只是畫面上的限制，後端還沒有權限檢查
  if (actor.role !== 'admin') {
    return <p className="text-slate-600">只有管理員可以建立病患資料，請從右上角切換角色。</p>
  }

  return (
    <>
      <Link to="/" className="text-sm text-sky-700 underline">
        ← 回病患清單
      </Link>
      <h1 className="mt-3 text-xl font-semibold">新增病患</h1>

      <form
        className="mt-4 grid max-w-md gap-4 rounded-md border border-slate-200 bg-white p-4"
        onSubmit={handleSubmit}
      >
        <label className="text-sm text-slate-600">
          病歷號
          <input
            name="mrn"
            required
            maxLength={32}
            pattern="[A-Za-z0-9\-]+"
            title="只能使用英文字母、數字和 -"
            className={INPUT_CLASS}
          />
        </label>
        <label className="text-sm text-slate-600">
          身分證字號（選填）
          <input
            name="national_id"
            maxLength={10}
            pattern="[A-Za-z][12][0-9]{8}"
            title="1 個英文字母加 9 碼數字"
            autoComplete="off"
            className={INPUT_CLASS}
          />
        </label>
        <label className="text-sm text-slate-600">
          姓名
          <input name="name" required maxLength={100} className={INPUT_CLASS} />
        </label>
        <label className="text-sm text-slate-600">
          性別
          <select name="gender" required defaultValue="" className={INPUT_CLASS}>
            <option value="" disabled>
              請選擇
            </option>
            {Object.entries(GENDER_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm text-slate-600">
          出生日期
          <input
            name="birth_date"
            type="date"
            required
            max={TODAY}
            className={INPUT_CLASS}
          />
        </label>

        {mutation.error && (
          <p role="alert" className="rounded-md bg-red-50 p-3 text-red-800">
            新增失敗：{mutation.error.message}
          </p>
        )}

        <button
          type="submit"
          disabled={mutation.isPending}
          className="justify-self-start rounded-md bg-slate-900 px-4 py-1.5 text-white disabled:opacity-50"
        >
          {mutation.isPending ? '儲存中…' : '建立病患'}
        </button>
      </form>
    </>
  )
}
