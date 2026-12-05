import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef, useState, type SubmitEvent } from 'react'
import type { Visit } from '../api/encounters'
import { createVitals, type VitalsCreate } from '../api/vitals'
import { formatTime, localNow } from '../time'

const FIELDS = [
  { key: 'systolic', label: '收縮壓 (mmHg)', min: 50, max: 300, step: 1 },
  { key: 'diastolic', label: '舒張壓 (mmHg)', min: 20, max: 200, step: 1 },
  { key: 'heart_rate', label: '心率 (次/分)', min: 20, max: 300, step: 1 },
  { key: 'temperature', label: '體溫 (°C)', min: 30, max: 45, step: 0.1 },
  { key: 'spo2', label: '血氧 (%)', min: 50, max: 100, step: 1 },
] as const

const INPUT_CLASS =
  'mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-base text-slate-900'

interface Props {
  patientId: string
  /** 進行中的訪視，量測會掛在它上面 */
  activeVisit?: Visit
  /** 還不知道有沒有進行中的訪視時，先不能送出 */
  disabled: boolean
}

export function VitalsForm({ patientId, activeVisit, disabled }: Props) {
  const queryClient = useQueryClient()
  const [defaultTime, setDefaultTime] = useState(localNow)
  const [formError, setFormError] = useState('')
  // 內容沒改就重送時沿用同一個 id，後端不會重複寫入
  const requestId = useRef<string | null>(null)

  const mutation = useMutation({
    mutationFn: (input: VitalsCreate) => createVitals(patientId, input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['vitals', patientId] }),
    // 失敗可能是訪視狀態已經改變
    onError: () => queryClient.invalidateQueries({ queryKey: ['visits', patientId] }),
  })

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const element = event.currentTarget
    const form = new FormData(element)
    const number = (key: string) => {
      const text = String(form.get(key) ?? '')
      return text === '' ? null : Number(text)
    }
    const values = {
      heart_rate: number('heart_rate'),
      systolic: number('systolic'),
      diastolic: number('diastolic'),
      temperature: number('temperature'),
      spo2: number('spo2'),
    }

    if (Object.values(values).every((v) => v === null)) {
      setFormError('至少要填一個量測項目')
      return
    }
    if ((values.systolic === null) !== (values.diastolic === null)) {
      setFormError('收縮壓和舒張壓要一起填')
      return
    }
    setFormError('')
    requestId.current ??= crypto.randomUUID()

    mutation.mutate(
      {
        request_id: requestId.current,
        encounter_id: activeVisit?.id ?? null,
        effective: new Date(String(form.get('effective'))).toISOString(),
        ...values,
      },
      {
        onSuccess: () => {
          requestId.current = null
          element.reset()
          setDefaultTime(localNow())
        },
      },
    )
  }

  const message = formError || (mutation.error && `儲存失敗：${mutation.error.message}`)

  return (
    <form
      className="grid gap-3 rounded-md border border-slate-200 bg-white p-4 sm:grid-cols-3"
      onSubmit={handleSubmit}
      onChange={() => {
        requestId.current = null
      }}
    >
      <p className="text-sm text-slate-600 sm:col-span-3">
        {activeVisit
          ? `記錄在進行中的訪視${activeVisit.start ? `（${formatTime(activeVisit.start)} 開始）` : ''}`
          : '目前沒有進行中的訪視，這次量測不會掛到訪視上。'}
      </p>
      <label className="text-sm text-slate-600 sm:col-span-3 sm:max-w-xs">
        量測時間
        <input
          key={defaultTime}
          name="effective"
          type="datetime-local"
          required
          defaultValue={defaultTime}
          className={INPUT_CLASS}
        />
      </label>
      {FIELDS.map(({ key, label, ...range }) => (
        <label key={key} className="text-sm text-slate-600">
          {label}
          <input name={key} type="number" inputMode="decimal" {...range} className={INPUT_CLASS} />
        </label>
      ))}
      <div className="flex items-end">
        <button
          type="submit"
          disabled={disabled || mutation.isPending}
          className="rounded-md bg-slate-900 px-4 py-1.5 text-white disabled:opacity-50"
        >
          {mutation.isPending ? '儲存中…' : '儲存量測'}
        </button>
      </div>
      {message && (
        <p role="alert" className="rounded-md bg-red-50 p-3 text-red-800 sm:col-span-3">
          {message}
        </p>
      )}
    </form>
  )
}
