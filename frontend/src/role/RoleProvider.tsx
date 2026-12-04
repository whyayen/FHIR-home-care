import { useQueryClient } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { RoleContext } from './context'
import { ACTORS, loadActor, saveActor } from './roles'

export function RoleProvider({ children }: { children: ReactNode }) {
  const [actor, setActor] = useState(loadActor)
  const queryClient = useQueryClient()

  function switchActor(practitionerId: string) {
    const next = ACTORS.find((a) => a.practitionerId === practitionerId)
    if (!next) return

    saveActor(next)
    setActor(next)

    // 不同角色可見的資料不同，清掉前一個角色的快取
    void queryClient.resetQueries()
  }

  return <RoleContext value={{ actor, switchActor }}>{children}</RoleContext>
}
