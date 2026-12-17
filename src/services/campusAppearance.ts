import type { RoleSnapshot } from '../domain/interview'
import { portraitKey, studentForBackground } from './avatars'

// Only a presentation hint. Never add it to the session, catalog or export.
type SeatRole = RoleSnapshot & { campusPersonaId?: string }
const studentVariants = new Set([
  'stu-postgrad-intern', 'stu-freshman-explore', 'stu-paper-start',
  'STU0-02', 'STU0-04', 'STU0-06', 'STU1-01',
])
const teacherVariants = new Set([
  'teacher-postgrad', 'T02_recommendation', 'T04_cross', 'T06_interview', 'T10_wellbeing',
  'AcademicPositioningAgent', 'TopicSupervisorAgent', 'TCH1-01', 'TCH3-02',
])

// The session catalog reuses one student ID across the built-in personas.
export function rolesForStage(roles: RoleSnapshot[], background?: string): SeatRole[] {
  const campusPersonaId = studentForBackground(background)
  if (!campusPersonaId) return roles
  return roles.map(role => role.type === 'student' ? { ...role, campusPersonaId } : role)
}

export function campusModel(role: SeatRole) {
  const key = portraitKey(role)
  if (role.type === 'teacher') return teacherVariants.has(key) ? 'teacher-f' : 'teacher-m'
  return studentVariants.has(key) ? 'student-f' : 'student-m'
}
