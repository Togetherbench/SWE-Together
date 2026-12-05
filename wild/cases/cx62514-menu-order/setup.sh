set -e
mkdir -p src/nav src/auth
cat > package.json <<'J'
{ "name": "admin-shell", "private": true, "type": "module", "scripts": { "test": "node --test" } }
J
cat > src/auth/sdk.ts <<'T'
// Child-app SDK. It keeps one shared session object, so logins must run one after another.
let current: string | undefined
export async function login(appId: string): Promise<string | undefined> {
  current = appId
  const ok = await fetch(`/api/${appId}/session`).then(r => r.ok).catch(() => false)
  return ok ? `user@${current}` : undefined
}
T
cat > src/apps.ts <<'T'
import { login } from './auth/sdk'

export const apps = [
  { id: 'goods', title: 'Goods' },
  { id: 'operations', title: 'Operations' },
]

export const menu = apps.map(app => app.id)

export async function initialize() {
  const hostUser = await login('host')
  const childUsers: (string | undefined)[] = []

  for (const app of apps) {
    childUsers.push(await login(app.id))
  }

  return hostUser ?? childUsers.find(user => user !== undefined)
}
T
cat > src/nav/NavBar.tsx <<'T'
import { apps, menu } from '../apps'

export function NavBar() {
  return (
    <nav className="admin-nav">
      {menu.map(id => {
        const app = apps.find(a => a.id === id)!
        return <a key={id} href={`/${id}`}>{app.title}</a>
      })}
    </nav>
  )
}
T
cat > CLAUDE.md <<'M'
# Project skill: careful-change
Inspect broadly, change narrowly. Before editing, check the full call chain and the actual dependencies of what you touch, then make the smallest complete change.
M
cp CLAUDE.md AGENTS.md
git init -q -b main && git add -A && git -c user.email=a@b -c user.name=dev commit -qm "admin nav: goods and operations"
