import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef, type SubmitEvent } from 'react'
import { COMMON_DIAGNOSES, createEpisode, type EpisodeCreate } from '../api/episodes'
import { localNow } from '../time'

const INPUT_CLASS =
  'mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-base text-slate-900'

export function EpisodeForm({ patientId }: { patientId: string }) {
  const queryClient = useQueryClient()
  // 內容沒改就重送時沿用同一個 id，後端不會重複建立
  const requestId = useRef<string | null>(null)
  const today = localNow().slice(0, 10)

  const mutation = useMutation({
    mutationFn: (input: EpisodeCreate) => createEpisode(patientId, input),
    // 失敗可能是別人已經收案，一樣重新載入
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['episodes', patientId] }),
  })

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    requestId.current ??= crypto.randomUUID()

    mutation.mutate({
      request_id: requestId.current,
      start: String(form.get('start')),
      diagnosis_code: String(form.get('diagnosis_code')).trim(),
      diagnosis_name: String(form.get('diagnosis_name')).trim(),
    })
  }

  return (
    <form
      className="grid items-end gap-3 rounded-md border border-slate-200 bg-white p-4 sm:grid-cols-[auto_10rem_1fr_auto]"
      onSubmit={handleSubmit}
      onChange={(event) => {
        requestId.current = null
        // 選到建議清單裡的代碼時，順便帶入診斷名稱
        const field: EventTarget = event.target
        if (!(field instanceof HTMLInputElement) || field.name !== 'diagnosis_code') return
        const match = COMMON_DIAGNOSES.find((d) => d.code === field.value.trim().toUpperCase())
        const name = event.currentTarget.elements.namedItem('diagnosis_name')
        if (match && name instanceof HTMLInputElement) name.value = match.name
      }}
    >
      <label className="text-sm text-slate-600">
        收案日期
        <input
          name="start"
          type="date"
          required
          max={today}
          defaultValue={today}
          className={INPUT_CLASS}
        />
      </label>
      <label className="text-sm text-slate-600">
        診斷碼（ICD-10-CM）
        <input
          name="diagnosis_code"
          required
          list="common-diagnoses"
          pattern="\s*[A-Za-z]\d[0-9A-Za-z](\.[0-9A-Za-z]{1,4})?\s*"
          title="例如 J18.9"
          autoComplete="off"
          className={INPUT_CLASS}
        />
        <datalist id="common-diagnoses">
          {COMMON_DIAGNOSES.map((d) => (
            <option key={d.code} value={d.code}>
              {d.name}
            </option>
          ))}
        </datalist>
      </label>
      <label className="text-sm text-slate-600">
        診斷名稱
        <input
          name="diagnosis_name"
          required
          maxLength={200}
          pattern=".*\S.*"
          title="請填寫診斷名稱"
          className={INPUT_CLASS}
        />
      </label>
      <button
        type="submit"
        disabled={mutation.isPending}
        className="rounded-md bg-slate-900 px-4 py-1.5 text-white disabled:opacity-50"
      >
        {mutation.isPending ? '儲存中…' : '收案'}
      </button>
      {mutation.error && (
        <p role="alert" className="rounded-md bg-red-50 p-3 text-red-800 sm:col-span-4">
          收案失敗：{mutation.error.message}
        </p>
      )}
    </form>
  )
}
