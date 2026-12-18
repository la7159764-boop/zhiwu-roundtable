import { Euler, Group, MathUtils, MeshStandardMaterial, Object3D, Quaternion, SkinnedMesh, Sphere, Vector3 } from 'three'
import { clone } from 'three/addons/utils/SkeletonUtils.js'
import { joint, seatPath, solveKnee, strideFoot, turnOffset } from './seating'

// Gesture curves live in the seated person's coordinate system. Each imported
// armature has its own bone axes, proportions and rest orientation.
function controls() {
  return {
    torso: new Object3D(), neck: new Object3D(), head: new Object3D(),
    leftArm: new Object3D(), rightArm: new Object3D(),
    leftForearm: new Object3D(), rightForearm: new Object3D(), rightHand: new Object3D(),
  }
}
export type GestureControls = ReturnType<typeof controls>
const sizes: Record<string, number> = { 'student-f': .87, 'student-m': .92, 'teacher-f': .89, 'teacher-m': .94 }
const axisX = new Vector3(1,0,0)
const axisZ = new Vector3(0,0,1)
const { lerp, smoothstep } = MathUtils

export function createParticipant(template: Group, model: string, cloth: number[]) {
  const object = clone(template) as Group
  object.updateMatrixWorld(true)
  const mesh = object.getObjectByProperty('isSkinnedMesh', true)
  if (!(mesh instanceof SkinnedMesh) || !(mesh.material instanceof MeshStandardMaterial)) {
    throw new Error('人物模型需要骨架和标准材质')
  }
  const material = mesh.material.clone()
  mesh.material = material
  // Mask by rest position and albedo so cuffs, skin and shirt collars keep
  // their original colours when multiple mentors share one mesh.
  material.onBeforeCompile = shader => {
    shader.uniforms.clothTint = { value: new Vector3().fromArray(cloth) }
    shader.uniforms.darkSuit = { value: model === 'teacher-m' ? 1 : 0 }
    shader.vertexShader = 'varying float garment;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\n garment = smoothstep(.91,1.05,position.y)*(1.-smoothstep(1.512,1.577,position.y));')
    shader.fragmentShader = 'varying float garment; uniform vec3 clothTint; uniform float darkSuit;\n'
      + shader.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
        float mask = 1. - darkSuit * smoothstep(.025,.16,diffuseColor.r);
        mask *= 1. - smoothstep(.035,.10,diffuseColor.r - diffuseColor.b);
        diffuseColor.rgb *= mix(vec3(1.),clothTint,garment * mask);`)
  }
  material.envMapIntensity = .74
  mesh.castShadow = mesh.receiveShadow = true
  mesh.frustumCulled = false
  mesh.userData.castInstance = true
  const scale = sizes[model]
  const read = (name: string) => {
    const node = mesh.skeleton.getBoneByName(name)
    if (!node) throw new Error(model + ' missing joint ' + name)
    return joint(node)
  }
  const hips = read('Hips')
  const spine = read('Spine')
  const neck = read('Neck')
  const head = read('Head')
  const gestures = controls()
  const limbs = (['Left','Right'] as const).map((side, i) => {
    const thigh = read(side+'UpLeg'), shin = read(side+'Leg'), foot = read(side+'Foot')
    const arm = read(side+'Arm'), elbow = read(side+'ForeArm'), hand = read(side+'Hand')
    const middle = read(side+'HandMiddle1')
    const bone = (a: typeof arm,b: typeof arm) => b.pos.clone().sub(a.pos).normalize()
    return {
      sign: i === 0 ? 1 : -1, arm, elbow, hand, thigh, shin, foot,
      target: new Vector3(),
      femur: thigh.pos.distanceTo(shin.pos), calf: shin.pos.distanceTo(foot.pos),
      upperLength: arm.pos.distanceTo(elbow.pos), foreLength: elbow.pos.distanceTo(hand.pos),
      thighDir: bone(thigh,shin), shinDir: bone(shin,foot),
      upperDir: bone(arm, elbow), lowerDir: bone(elbow, hand), palmDir: bone(hand,middle),
      shoulderCue: i === 0 ? gestures.leftArm : gestures.rightArm,
      elbowCue: i === 0 ? gestures.leftForearm : gestures.rightForearm,
    }
  })
  const thighHeight = (limbs[0].thigh.pos.y + limbs[1].thigh.pos.y) * .5
  object.scale.setScalar(scale)
  const knee = new Vector3(), dir = new Vector3(), aim = new Vector3()
  const euler = new Euler(), twist = new Quaternion()
  const shoulder = new Vector3()
  const hit = new Vector3(), sphere = new Sphere()
  // Picking a skinned million-triangle source on every pointer event is expensive.
  mesh.raycast = ({ray,near,far}, hits) => {
    for (const point of [head,neck,spine,hips]) {
      point.node.getWorldPosition(sphere.center)
      sphere.radius = point === head ? .16 : .205
      if (!ray.intersectSphere(sphere, hit)) continue
      const distance = ray.origin.distanceTo(hit)
      if (distance>=near && distance<=far) hits.push({distance, point:hit.clone(), object:mesh})
      return
    }
  }
  const grip = new Group()
  limbs[1].hand.node.add(grip)
  grip.position.copy(limbs[1].palmDir).multiplyScalar(.095).applyQuaternion(
    limbs[1].hand.node.getWorldQuaternion(new Quaternion()).invert())
  const face = new Group()
  head.node.add(face)
  face.position.set(0,.243,0).applyQuaternion(head.node.getWorldQuaternion(new Quaternion()).invert())

  function pose(progress: number, leaving = false) {
    const path = seatPath(progress,leaving)
    const {sit, lean, gesture} = path
    const walking = 1 - smoothstep(progress,.31,.5)
    const beat = Math.sin(progress * Math.PI * 8) * walking
    // Lower the pelvis just enough for *both* ankles to reach their marks.
    // Clamping the shin alone makes the planted foot float during a long stride.
    let rootY = lerp(-.014 - .009*beat*beat, .548 - thighHeight*scale, sit)
    object.position.set(path.x, 0, path.z)
    for (const {sign, foot, target, thigh, femur, calf} of limbs) {
      strideFoot(progress,sign,target,leaving)
      target.x += sign * (.103 - .025*sit)
      target.z += .023*sit + .202*path.tuck
      target.y += foot.pos.y*scale + .003
      turnOffset(path.yaw, target.sub(object.position)).divideScalar(scale)
      const across = (target.x-thigh.pos.x)**2 + (target.z-thigh.pos.z)**2
      const maxDrop = Math.sqrt(Math.max(0,(femur+calf-.001)**2 - across))
      rootY = Math.min(rootY, scale*(target.y+maxDrop-thigh.pos.y))
    }
    object.position.y = rootY
    object.rotation.y = path.yaw
    const fading = path.opacity < 1
    if (material.transparent !== fading) {
      material.transparent = fading
      material.depthWrite = !fading
      material.needsUpdate = true
    }
    material.opacity = path.opacity
    const torso = gestures.torso.rotation
    spine.delta.setFromEuler(euler.set(torso.x*gesture+.37*lean+.04*walking,torso.y*gesture,beat*.026))
    spine.apply()
    neck.delta.copy(spine.delta).multiply(twist.setFromEuler(euler.set(-.13*lean,gestures.neck.rotation.y*gesture,0)))
    neck.apply(spine.delta)
    const gaze = gestures.head.rotation
    head.delta.copy(neck.delta).multiply(twist.setFromEuler(euler.set(
      gaze.x*gesture-.10*lean, gaze.y*gesture + (leaving ? .26*Math.sin(path.yaw) : -.5*path.yaw), gaze.z*gesture)))
    head.apply(neck.delta)

    for (const leg of limbs) {
      const {sign, thigh, shin, foot, arm, elbow, hand, elbowCue, shoulderCue} = leg
      const footTarget = leg.target
      footTarget.y -= rootY / scale
      solveKnee(thigh.pos,footTarget,leg.femur,leg.calf,knee,dir)
      thigh.delta.setFromUnitVectors(leg.thighDir,aim.subVectors(knee,thigh.pos).normalize())
      shin.delta.setFromUnitVectors(leg.shinDir,aim.subVectors(footTarget,knee).normalize())
      foot.delta.identity()
      thigh.apply()
      shin.apply(thigh.delta)
      foot.apply(shin.delta)

      const reach = smoothstep(progress,.53,.94)
      const swing = beat*sign
      const passing = smoothstep(progress,.15,.26)*(1-smoothstep(progress,.45,.52))
      aim.set(sign*(.18 + .10*lean - .13*passing),-1,.07+.44*reach+.58*lean+.27*swing - passing*.53)
        .normalize().applyAxisAngle(axisX,shoulderCue.rotation.x*gesture)
        .applyAxisAngle(axisZ,shoulderCue.rotation.z*gesture)
      arm.delta.setFromUnitVectors(leg.upperDir,aim)
      arm.apply(spine.delta)
      // Swing the forearms over the rim before lowering the hips. The wrist
      // height follows each skeleton's elbow position, even for shorter arms.
      const lift = smoothstep(progress,.34,.50)
      shoulder.subVectors(arm.pos,spine.pos).applyQuaternion(spine.delta).add(spine.pos)
      const elbowHeight = (shoulder.y + aim.y * leg.upperLength)*scale + rootY
      const incline = MathUtils.clamp((.828-elbowHeight)/(scale*leg.foreLength), .025, .65)
      aim.set(sign*lerp(.04,-.32,reach),lerp(-1,incline,lift)+lean*.18,.18+.82*lift+.22*swing)
        .normalize().applyEuler(euler.set(elbowCue.rotation.x*gesture,elbowCue.rotation.y*gesture,0))
      elbow.delta.setFromUnitVectors(leg.lowerDir,aim)
      elbow.apply(arm.delta)
      // Turn the palm down over the desk, easing back into a neutral hand on exit.
      aim.x -= sign*.10*reach
      aim.y -= .09*reach
      aim.normalize()
      hand.delta.setFromUnitVectors(leg.palmDir,aim).premultiply(
        twist.setFromAxisAngle(aim,sign*(1.35+1.55*reach)+(sign === -1 ? gestures.rightHand.rotation.z*gesture : 0)))
      hand.apply(elbow.delta)
    }
    return path
  }

  return { ...gestures, object, face, grip, pose }
}
