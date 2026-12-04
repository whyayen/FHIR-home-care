import { BrowserRouter, Route, Routes } from 'react-router'
import { Layout } from './components/Layout'
import { PatientDetailPage } from './pages/PatientDetailPage'
import { PatientListPage } from './pages/PatientListPage'
import { PatientNewPage } from './pages/PatientNewPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<PatientListPage />} />
          <Route path="patients/new" element={<PatientNewPage />} />
          <Route path="patients/:patientId" element={<PatientDetailPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
