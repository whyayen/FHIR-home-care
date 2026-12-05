export function formatTime(iso: string): string {
  return new Date(iso).toLocaleString('zh-TW', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}

/** datetime-local 欄位需要本地時間的 YYYY-MM-DDTHH:mm */
export function localNow(): string {
  return new Date().toLocaleString('sv-SE').slice(0, 16).replace(' ', 'T')
}
