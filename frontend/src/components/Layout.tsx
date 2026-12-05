import { Link, Outlet } from 'react-router'
import { useRole } from '../role/context'
import { ACTORS } from '../role/roles'
import { BackendStatus } from './BackendStatus'

export function Layout() {
  const { actor, switchActor } = useRole()

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <Link to="/" className="font-semibold">
            居家照護
          </Link>
          <div className="flex items-center gap-3">
            <BackendStatus />
            <select
              aria-label="切換角色"
              className="rounded-md border border-slate-300 bg-white px-2 py-1.5"
              value={actor.practitionerId}
              onChange={(e) => switchActor(e.target.value)}
            >
              {ACTORS.map((a) => (
                <option key={a.practitionerId} value={a.practitionerId}>
                  {a.label}
                </option>
              ))}
            </select>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-4xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
