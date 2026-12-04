import { useParams } from 'react-router'

export function PatientDetailPage() {
  const { patientId } = useParams()

  return (
    <>
      <h1 className="text-xl font-semibold">病患 {patientId}</h1>
      <p className="mt-2 text-slate-600">收案、訪視、量測與趨勢圖會放在這裡。</p>
    </>
  )
}
