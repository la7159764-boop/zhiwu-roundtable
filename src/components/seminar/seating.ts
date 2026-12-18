import { MathUtils, Quaternion, Vector3, type Object3D } from 'three'

export const seatingDuration = 1960
export const leavingDuration = 1920
const { smoothstep, smootherstep, clamp } = MathUtils
const up = new Vector3(0, 1, 0)
const forward = new Vector3(0, 0, 1)

// Positive Z faces the tabletop. Rise along the same path as sitting, then
// pivot into the aisle. An interrupted arrival can retrace a partial step.
export function seatPath(progress: number, leaving = false) {
  const p = clamp(progress, 0, 1)
  const stride = smoothstep(p, 0, .29)
  const sideways = smoothstep(p, .18, .49)
  const sit = smootherstep(p, .47, .84)
  const tuck = smootherstep(p, .80, 1)
  const lean = smoothstep(p, .39, .62) * (1 - smoothstep(p, .62, .9))
  return {
    x: .47 * (1 - sideways),
    z: -.65 * (1 - stride) - .19 * smoothstep(p, .48, .77) + .19 * tuck,
    yaw: leaving ? Math.PI * (1-smoothstep(p,.11,.49)) :
      -.61 * Math.sin(Math.PI * smoothstep(p, .02, .49)),
    chair: -.04 - .36 * (1 - smoothstep(p, .43, .80)) - .19 * (1 - tuck)
      + (leaving ? .46*(1-smoothstep(p,.065,.265)) : 0),
    sit, lean, tuck,
    gesture: smoothstep(p, .83, 1),
    opacity: smoothstep(p, .01, .15),
    furniture: smoothstep(p, 0, .15),
  }
}

// Analytic two-link inverse kinematics. Orientations are absolute offsets from
// the imported rest frame. The local rotations are derived in participant.ts.
export function solveKnee(start: Vector3, goal: Vector3, thigh: number, calf: number,
  knee: Vector3, direction: Vector3) {
  direction.subVectors(goal, start)
  const distance = clamp(direction.length(), Math.abs(thigh-calf)+.0001, thigh+calf-.0001)
  direction.normalize()
  const along = (distance*distance + thigh*thigh - calf*calf) / (2*distance)
  const reach = Math.sqrt(Math.max(0, thigh*thigh - along*along))
  knee.copy(forward).addScaledVector(direction, -direction.z).normalize()
    .multiplyScalar(reach).addScaledVector(direction, along).add(start)
  return knee
}

export function joint(node: Object3D) {
  const bind = node.getWorldQuaternion(new Quaternion())
  const inverseParent = node.parent!.getWorldQuaternion(new Quaternion()).invert()
  const pos = node.getWorldPosition(new Vector3())
  const delta = new Quaternion()
  const rotation = new Quaternion()
  function apply(parent?: Quaternion) {
    rotation.copy(delta)
    if (parent) rotation.premultiply(temp.copy(parent).invert())
    node.quaternion.copy(inverseParent).multiply(rotation).multiply(bind).normalize()
  }
  const temp = new Quaternion()
  return { node, pos, delta, apply }
}

export function strideFoot(progress: number, side: number, out: Vector3, leaving = false) {
  if (leaving && progress < .49) {
    // Keep the support foot still while the other foot steps around the chair.
    const left = side===1
    const a = 1-smoothstep(progress, left ? .38 : .29, left ? .49 : .40)
    const b = 1-smoothstep(progress, left ? .20 : .105, left ? .31 : .22)
    const c = left ? 1-smoothstep(progress,.017,.123) : 0
    const x = left ? .085*a + .192*b : .445*a + .245*b
    const z = left ? .03-.116*a-.117*b-.486*c : .03+.068*a-.579*b
    const lift = .043 * (Math.sin(Math.PI*a)+Math.sin(Math.PI*b)+Math.sin(Math.PI*c))
    return out.set(x,lift,z)
  }
  // One foot remains planted through each weight transfer. Feet cross the
  // aisle in two beats, stop in front of the seat, then slide in with it.
  const left = side === 1
  const a = smoothstep(progress, left ? .00 : .09, left ? .15 : .245)
  const b = smoothstep(progress, left ? .28 : .175, left ? .46 : .34)
  const x = left ? .47*(1-b) : .47 - .14*a - .33*b
  const z = -.64 + (left ? .45 : .60)*a + (left ? .22 : .07)*b
  const lift = .044 * (Math.sin(Math.PI*a) + Math.sin(Math.PI*b))
  return out.set(x, lift, z)
}

export function turnOffset(yaw: number, value: Vector3) {
  return value.applyAxisAngle(up, -yaw)
}
