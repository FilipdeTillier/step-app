import { useEffect, useState } from 'react'
import { PlansPage } from './features/plans/PlansPage'
import { RegisterPage } from './features/users/RegisterPage'
import { WorkoutPage } from './features/workout/WorkoutPage'

const REGISTER_HASH = '#/register'
const PLANS_HASH = '#/plans'

function useHash(): string {
  const [hash, setHash] = useState(window.location.hash)

  useEffect(() => {
    const onHashChange = () => setHash(window.location.hash)
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  return hash
}

function NavLink({ href, active, children }: { href: string; active: boolean; children: string }) {
  return (
    <a
      href={href}
      aria-current={active ? 'page' : undefined}
      className={`rounded-full px-4 py-1 text-sm font-medium ${
        active ? 'bg-gray-900 text-white' : 'text-gray-600 hover:bg-gray-200'
      }`}
    >
      {children}
    </a>
  )
}

function Page({ hash }: { hash: string }) {
  if (hash === REGISTER_HASH) return <RegisterPage />
  if (hash === PLANS_HASH) return <PlansPage />
  return <WorkoutPage />
}

function App() {
  const hash = useHash()
  const isRegister = hash === REGISTER_HASH
  const isPlans = hash === PLANS_HASH

  return (
    <>
      <nav className="fixed top-4 left-4 z-10 flex gap-2">
        <NavLink href="#/" active={!isRegister && !isPlans}>
          Trening
        </NavLink>
        <NavLink href={PLANS_HASH} active={isPlans}>
          Plany
        </NavLink>
        <NavLink href={REGISTER_HASH} active={isRegister}>
          Załóż konto
        </NavLink>
      </nav>
      <Page hash={hash} />
    </>
  )
}

export default App
