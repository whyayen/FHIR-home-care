import { createContext, useContext } from 'react'
import type { Actor } from './roles'

export interface RoleContextValue {
  actor: Actor
  switchActor: (practitionerId: string) => void
}

export const RoleContext = createContext<RoleContextValue | null>(null)

export function useRole(): RoleContextValue {
  const value = useContext(RoleContext)

  if (!value) throw new Error('useRole 必須在 RoleProvider 內使用')

  return value
}
