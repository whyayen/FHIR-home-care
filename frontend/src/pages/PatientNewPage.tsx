import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router'
import { createPatient } from '../api/patients'
import { PatientForm } from '../components/PatientForm'

export function PatientNewPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const mutation = useMutation({
    mutationFn: createPatient,
    onSuccess: async (patient) => {
      await queryClient.invalidateQueries({ queryKey: ['patients'] })
      await navigate(`/patients/${patient.id}`)
    },
  })

  return (
    <>
      <Link to="/" className="text-sm text-sky-700 underline">
        ← 回病患清單
      </Link>
      <h1 className="mt-3 text-xl font-semibold">新增病患</h1>

      <PatientForm
        submitLabel="建立病患"
        isPending={mutation.isPending}
        error={
          mutation.error && (
            <p role="alert" className="rounded-md bg-red-50 p-3 text-red-800">
              新增失敗：{mutation.error.message}
            </p>
          )
        }
        onSubmit={(input) => mutation.mutate(input)}
      />
    </>
  )
}
