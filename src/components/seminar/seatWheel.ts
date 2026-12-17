export type View = 'front' | 'left' | 'right'
export interface Shot {
  width: number
  height: number
  keys: string[]
  /** -1 shows every participant. Other values address slots around the wheel. */
  focus: number
}
export interface SeatPose {
  x: number
  y: number
  height: number
  opacity: number
  view: View
}

// Cross the last/first seam in one step. Reverse direction when the two
// participants swap, and resolve diametrically opposite seats consistently.
export function wheelSteps(from: number, to: number, count: number) {
  const steps = to - from
  if (count < 2) return 0
  if (Math.abs(steps) <= count / 2) return steps
  return steps + (steps > 0 ? -count : count)
}

export function shotSteps(before: Shot, after: Shot) {
  if (before.focus < 0 || after.focus < 0 || before.keys.length !== after.keys.length ||
    before.keys.some((id, i) => id !== after.keys[i])) return 0
  return wheelSteps(before.focus, after.focus, after.keys.length)
}

export function seatPose(shot: Shot, index: number, offset = 0): SeatPose {
  const { width, height, focus, keys } = shot
  const n = keys.length
  const center = width / 2
  const baseline = height * .70
  const close = Math.min(height * .73, width * .71)
  if (focus < 0) {
    const edge = n <= 1 ? 0 : 2 * index / (n - 1) - 1
    const x = center + edge * (width - width / n) * .48
    return {
      x, y: baseline + height * (n === 2 ? .035 : .082) * edge ** 2,
      height: Math.min(close, width / n * (n === 2 ? .88 : 1.02)) * (1 + .06 * edge ** 2),
      opacity: 1,
      view: Math.abs(edge) < .4 ? 'front' : edge < 0 ? 'right' : 'left',
    }
  }

  // A finite sector faces the lens. Slots disappear behind the lens
  // before wrapping to the opposite side during a multi-seat rotation.
  const phase = focus + offset
  const delta = n <= 2 ? index - phase : wheelSteps(phase, index, n)
  const distance = Math.abs(delta)
  const limit = n <= 2 ? 1.7 : Math.min(1.7, n / 2)
  const theta = Math.min(1, distance / limit) * Math.PI / 2
  const reach = Math.sin(theta)
  const depth = 1 - Math.cos(theta)
  // Reserve at least one half-nameplate on either edge, also for a three-seat wheel.
  const radius = Math.min((center - Math.max(38, width * .12)) / Math.sin(Math.PI / (2 * limit)), close * 1.14)
  return {
    x: center + Math.sign(delta) * radius * reach,
    y: baseline + height * .16 * depth,
    height: close * (1 - .87 * depth),
    opacity: Math.max(0, Math.min(1, (limit - distance) / (limit - 1))),
    view: distance < .55 ? 'front' : delta < 0 ? 'right' : 'left',
  }
}

export function wheelTrack(before: Shot, after: Shot, index: number) {
  const steps = shotSteps(before, after)
  if (!steps) return []
  const frames = 16 * Math.abs(steps)
  return Array.from({ length: frames + 1 }, (_, i) => seatPose(before, index, steps * i / frames))
}
