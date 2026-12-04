import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { ApiError } from './api/client.ts'
import App from './App.tsx'
import './index.css'
import { RoleProvider } from './role/RoleProvider.tsx'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // 4xx 重試也不會成功，只重試伺服器或網路錯誤
      retry: (failureCount, error) =>
        !(error instanceof ApiError && error.status < 500) && failureCount < 2,
    },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RoleProvider>
        <App />
      </RoleProvider>
    </QueryClientProvider>
  </StrictMode>,
)
