import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef, useState, type SubmitEvent } from 'react'
import { createVisit, type VisitCreate } from '../api/encounters'
import { localNow } from '../time'

const INPUT_CLASS =
  'mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-base text-slate-900'

export function VisitForm({ patientId }: { patientId: string }) {
  const queryClient = useQueryClient()
  const [defaultTime, setDefaultTime] = useState(localNow)
  // 內容沒改就重送時沿用同一個 id，後端不會重複建立
  const requestId = useRef<string | null>(null)

  const mutation = useMutation({
    mutationFn: (input: VisitCreate) => createVisit(patientId, input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['visits', patientId] }),
  })

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const element = event.currentTarget
    const form = new FormData(element)
    requestId.current ??= crypto.randomUUID()

    mutation.mutate(
      {
        request_id: requestId.current,
        scheduled: new Date(String(form.get('scheduled'))).toISOString(),
        reason: String(form.get('reason')).trim(),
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

  return (
    <form
      className="grid items-end gap-3 rounded-md border border-slate-200 bg-white p-4 sm:grid-cols-[auto_1fr_auto]"
      onSubmit={handleSubmit}
      onChange={() => {
        requestId.current = null
      }}
    >
      <label className="text-sm text-slate-600">
        預計時間
        <input
          key={defaultTime}
          name="scheduled"
          type="datetime-local"
          required
          defaultValue={defaultTime}
          className={INPUT_CLASS}
        />
      </label>
      <label className="text-sm text-slate-600">
        訪視原因
        <input
          name="reason"
          required
          maxLength={200}
          pattern=".*\S.*"
          title="請填寫訪視原因"
          className={INPUT_CLASS}
        />
      </label>
      <button
        type="submit"
        disabled={mutation.isPending}
        className="rounded-md bg-slate-900 px-4 py-1.5 text-white disabled:opacity-50"
      >
        {mutation.isPending ? '儲存中…' : '排訪視'}
      </button>
      {mutation.error && (
        <p role="alert" className="rounded-md bg-red-50 p-3 text-red-800 sm:col-span-3">
          排訪視失敗：{mutation.error.message}
        </p>
      )}
    </form>
  )
}
