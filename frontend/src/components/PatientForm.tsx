import type { ReactNode, SubmitEvent } from 'react'
import { GENDER_LABELS, type Gender, type Patient, type PatientCreate } from '../api/patients'

const INPUT_CLASS =
  'mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-base text-slate-900 read-only:bg-slate-100'

// sv-SE 的日期格式剛好是 YYYY-MM-DD，且使用本地時區
const TODAY = new Date().toLocaleDateString('sv-SE')

interface Props {
  /** 編輯時帶入現有資料，病歷號不能修改 */
  patient?: Patient
  submitLabel: string
  isPending: boolean
  /** 顯示在按鈕上方的錯誤訊息 */
  error?: ReactNode
  onSubmit: (input: PatientCreate) => void
}

export function PatientForm({ patient, submitLabel, isPending, error, onSubmit }: Props) {
  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const text = (key: string) => String(form.get(key) ?? '').trim()

    onSubmit({
      mrn: text('mrn'),
      national_id: text('national_id') || null,
      name: text('name'),
      gender: text('gender') as Gender,
      birth_date: text('birth_date'),
    })
  }

  return (
    <form
      className="mt-4 grid max-w-md gap-4 rounded-md border border-slate-200 bg-white p-4"
      onSubmit={handleSubmit}
    >
      <label className="text-sm text-slate-600">
        病歷號{patient && '（不能修改）'}
        <input
          name="mrn"
          required={!patient}
          readOnly={Boolean(patient)}
          defaultValue={patient?.mrn ?? ''}
          maxLength={patient ? undefined : 32}
          pattern={patient ? undefined : '[A-Za-z0-9\\-]+'}
          title={patient ? undefined : '只能使用英文字母、數字和 -'}
          className={INPUT_CLASS}
        />
      </label>
      <label className="text-sm text-slate-600">
        身分證字號（選填）
        <input
          name="national_id"
          defaultValue={patient?.national_id ?? ''}
          maxLength={10}
          pattern="[A-Za-z][12][0-9]{8}"
          title="1 個英文字母加 9 碼數字"
          autoComplete="off"
          className={INPUT_CLASS}
        />
      </label>
      <label className="text-sm text-slate-600">
        姓名
        <input
          name="name"
          required
          maxLength={100}
          defaultValue={patient?.name}
          className={INPUT_CLASS}
        />
      </label>
      <label className="text-sm text-slate-600">
        性別
        <select name="gender" required defaultValue={patient?.gender ?? ''} className={INPUT_CLASS}>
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
          defaultValue={patient?.birth_date ?? ''}
          className={INPUT_CLASS}
        />
      </label>

      {error}

      <button
        type="submit"
        disabled={isPending}
        className="justify-self-start rounded-md bg-slate-900 px-4 py-1.5 text-white disabled:opacity-50"
      >
        {isPending ? '儲存中…' : submitLabel}
      </button>
    </form>
  )
}
