import { Box3, Matrix4, MeshStandardMaterial, Ray, SkinnedMesh, Sphere, Vector3 } from 'three'
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import type { RoleSnapshot } from '../../domain/interview'
import { portraitKey } from '../../services/avatars'
import { campusModel } from '../../services/campusAppearance'
import type { WhitePersonRig, WhitePersonTemplate } from './participant'

interface Skin {
  mesh: SkinnedMesh
  bounds: Box3[]
}

interface Entry {
  controller: AbortController
  seats: Map<WhitePersonRig, { target: SkinnedMesh, fallback?: string }>
  skin?: Skin
}

// Portrait vertices are rigidly assigned to individual bones. Pick against
// their moving boxes instead of CPU-skinning every triangle on pointermove.
function boneBounds(mesh: SkinnedMesh) {
  const { position, skinIndex } = mesh.geometry.attributes
  const bounds = mesh.skeleton.bones.map(() => new Box3())
  const point = new Vector3()
  for (let i = 0; i < position.count; i++) {
    bounds[skinIndex.getX(i)].expandByPoint(point.fromBufferAttribute(position, i))
  }
  return bounds.map((box, i) => box.applyMatrix4(mesh.skeleton.boneInverses[i]))
}

function applySkin(body: WhitePersonRig, target: SkinnedMesh, { mesh, bounds }: Skin) {
  // Only the tinted white placeholder belongs to this seat. The new material
  // and geometry are owned by the cache, even when only one seat uses them.
  if (target.userData.clonedRoleMaterial) {
    for (const material of body.roleMaterials.splice(0)) material.dispose()
    delete target.userData.clonedRoleMaterial
  }
  target.geometry = mesh.geometry
  target.material = mesh.material
  target.boundingBox = mesh.geometry.boundingBox!.clone().expandByScalar(0.12)
  target.boundingSphere = target.boundingBox.getBoundingSphere(new Sphere())

  const inverse = new Matrix4()
  const ray = new Ray()
  const point = new Vector3()
  target.raycast = ({ ray: worldRay, near, far }, hits) => {
    for (let i = 0; i < bounds.length; i++) {
      const world = target.skeleton.bones[i].matrixWorld
      ray.copy(worldRay).applyMatrix4(inverse.copy(world).invert())
      if (!ray.intersectBox(bounds[i], point)) continue
      const distance = point.applyMatrix4(world).distanceTo(worldRay.origin)
      if (distance >= near && distance <= far) hits.push({ distance, point: point.clone(), object: target })
    }
  }
}

export function createCampusSkins(lightweight = false) {
  let templatePromise: Promise<WhitePersonTemplate> | undefined
  const draco = new DRACOLoader().setDecoderPath(`${import.meta.env.BASE_URL}draco/`).setWorkerLimit(2)
  const loader = new GLTFLoader().setDRACOLoader(draco)
  const entries = new Map<string, Entry>()
  const failed = new Set<string>()
  let closed = false
  let loading = 0

  async function loadScene(path: string, signal?: AbortSignal) {
    loading++
    try {
      const response = await fetch(`${import.meta.env.BASE_URL}${path}.glb`, { signal })
      if (!response.ok) throw new Error(`HTTP ${response.status}`)
      const data = await response.arrayBuffer()
      signal?.throwIfAborted()
      return (await loader.parseAsync(data, import.meta.env.BASE_URL)).scene
    } finally {
      // A Draco worker cannot be terminated mid-decode without stranding its promise.
      if (--loading === 0 && closed) draco.dispose()
    }
  }

  function loadWhitePerson() {
    return templatePromise ??= loadScene('models/white-person')
      .then(object => ({ object }))
      .catch(error => {
        templatePromise = undefined
        throw error
      })
  }

  function release(mesh: SkinnedMesh) {
    mesh.geometry.dispose()
    const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material]
    for (const material of materials) material.dispose()
    mesh.skeleton.dispose()
  }

  async function load(path: string, entry: Entry, target: SkinnedMesh) {
    const { signal } = entry.controller
    try {
      const scene = await loadScene(path, signal)
      const mesh = scene.getObjectByProperty('isSkinnedMesh', true)
      if (!(mesh instanceof SkinnedMesh)) throw new Error('缺少蒙皮网格')
      const rig = target.skeleton
      if (signal.aborted || !(mesh.material instanceof MeshStandardMaterial) ||
        !mesh.material.vertexColors || !mesh.geometry.hasAttribute('skinWeight') ||
        !mesh.geometry.hasAttribute('skinIndex') || !target.bindMatrix.equals(mesh.bindMatrix) ||
        rig.bones.length !== mesh.skeleton.bones.length ||
        rig.bones.some((bone, i) => bone.name !== mesh.skeleton.bones[i].name ||
          !rig.boneInverses[i].equals(mesh.skeleton.boneInverses[i]))) {
        release(mesh)
        throw new Error('顶点颜色或骨架与圆桌人物不兼容')
      }
      if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox()
      entry.skin = { mesh, bounds: boneBounds(mesh) }
    } catch (error) {
      if (signal.aborted) return
      entries.delete(path)
      failed.add(path)
      console.warn(`圆桌形象 ${path} 加载失败`, error)
    }
    for (const [body, seat] of entry.seats) {
      if (!body.object.parent?.parent) continue
      if (entry.skin) applySkin(body, seat.target, entry.skin)
      else if (seat.fallback) request(body, seat.target, seat.fallback)
    }
  }

  function request(body: WhitePersonRig, target: SkinnedMesh, path: string, fallback?: string) {
    if (failed.has(path)) {
      if (fallback) request(body, target, fallback)
      return
    }
    let entry = entries.get(path)
    if (!entry) {
      entry = { controller: new AbortController(), seats: new Map() }
      entries.set(path, entry)
      void load(path, entry, target)
    }
    entry.seats.set(body, { target, fallback })
    if (entry.skin) applySkin(body, target, entry.skin)
  }

  function attach(body: WhitePersonRig, role: RoleSnapshot) {
    if (closed || import.meta.env.VITE_CAMPUS_MODELS === 'false') return
    const target = body.object.getObjectByProperty('isSkinnedMesh', true)
    if (!(target instanceof SkinnedMesh)) return
    for (const entry of entries.values()) entry.seats.delete(body)
    const portrait = portraitKey(role)
    const path = lightweight ? `portraits/mobile/${portrait}` : `portraits/${portrait}`
    request(body, target, path, lightweight ? `portraits/${portrait}` : `models/${campusModel(role)}`)
  }

  // Rebuilding a table replaces every seat. Keep shared assets and pending
  // loads alive until all replacement seats have claimed their portraits.
  function prune() {
    for (const [path, entry] of entries) {
      for (const body of entry.seats.keys()) {
        if (closed || !body.object.parent?.parent) entry.seats.delete(body)
      }
      if (entry.seats.size) continue
      if (entry.skin) release(entry.skin.mesh)
      else entry.controller.abort()
      entries.delete(path)
    }
  }

  function dispose() {
    closed = true
    prune()
    failed.clear()
    if (!loading) draco.dispose()
  }

  return { loadWhitePerson, attach, prune, dispose }
}
