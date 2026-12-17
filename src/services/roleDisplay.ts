import type { RoleSnapshot } from '../domain/interview'

const key = 'zhiwu:live-role-overrides:v1'
type Overrides = Record<string, Partial<Pick<RoleSnapshot, 'name' | 'expertise' | 'knowledgeBoundary'>>>

// Keep display overrides local. The server's catalog and submitted role IDs stay untouched.
export function liveDisplayOverrides(): Record<string, Overrides> {
  try {
    const saved = JSON.parse(localStorage.getItem(key) ?? '{}')
    if (saved && typeof saved === 'object' && !Array.isArray(saved)) return saved
  } catch {
    // Storage may be unavailable or contain an incomplete record.
  }
  return {}
}

export function persistLiveRoleOverrides(sessionId: string, overrides: Overrides) {
  try {
    localStorage.setItem(key, JSON.stringify({ ...liveDisplayOverrides(), [sessionId]: overrides }))
  } catch {
    // The interview can still proceed without local display preferences.
  }
}

export function displayRoles(roles: RoleSnapshot[], overrides?: Overrides): RoleSnapshot[] {
  if (!overrides) return roles
  return roles.map(role => {
    const patch = overrides[role.id]
    if (!patch) return role
    return {
      ...role,
      name: patch.name?.trim() || role.name,
      expertise: patch.expertise?.trim() || role.expertise,
      knowledgeBoundary: patch.knowledgeBoundary?.trim() || role.knowledgeBoundary,
    }
  })
}
