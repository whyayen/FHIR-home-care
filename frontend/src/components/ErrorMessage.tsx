interface Props {
  error: Error
  onRetry: () => void
}

export function ErrorMessage({ error, onRetry }: Props) {
  return (
    <div role="alert" className="mt-4 rounded-md border border-red-200 bg-red-50 p-4 text-red-800">
      <p>載入失敗：{error.message}</p>
      <button type="button" className="mt-2 text-sm font-medium underline" onClick={onRetry}>
        重試
      </button>
    </div>
  )
}
