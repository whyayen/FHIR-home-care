import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { VITAL_LABELS, type VitalKind, type VitalRecord } from '../api/vitals'
import { formatTime } from '../time'

const SINGLE = [{ key: 'value', color: '#0369a1' }] as const
const BLOOD_PRESSURE = [
  { key: 'systolic', name: '收縮壓', color: '#0369a1' },
  { key: 'diastolic', name: '舒張壓', color: '#c2410c' },
] as const

export function VitalsChart({ kind, records }: { kind: VitalKind; records: VitalRecord[] }) {
  // API 回傳最新的在前，畫圖要由舊到新
  const points = records
    .map((r) => ({ ...r, time: new Date(r.effective).getTime() }))
    .sort((a, b) => a.time - b.time)
  const series = kind === 'blood_pressure' ? BLOOD_PRESSURE : SINGLE
  const unit = records[0]?.unit ?? ''

  return (
    <figure className="rounded-md border border-slate-200 bg-white p-3">
      <figcaption className="mb-2 text-sm font-medium">
        {VITAL_LABELS[kind]}（{unit}）
      </figcaption>
      <ResponsiveContainer width="100%" height={200}>
        <LineChart data={points} margin={{ top: 4, right: 12, bottom: 0, left: -16 }}>
          <CartesianGrid stroke="#e2e8f0" vertical={false} />
          <XAxis
            dataKey="time"
            type="number"
            scale="time"
            domain={['dataMin', 'dataMax']}
            tickFormatter={(t: number) => formatTime(new Date(t).toISOString())}
            tick={{ fontSize: 11 }}
            minTickGap={24}
          />
          <YAxis domain={['auto', 'auto']} tick={{ fontSize: 11 }} />
          <Tooltip labelFormatter={(t) => formatTime(new Date(Number(t)).toISOString())} />
          {series.length > 1 && <Legend />}
          {series.map((s) => (
            <Line
              key={s.key}
              dataKey={s.key}
              name={'name' in s ? s.name : VITAL_LABELS[kind]}
              stroke={s.color}
              strokeWidth={2}
              dot={{ r: 3 }}
              isAnimationActive={false}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </figure>
  )
}
