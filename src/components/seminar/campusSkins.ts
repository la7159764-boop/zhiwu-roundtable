import { Group, Mesh, MeshStandardMaterial, SkinnedMesh, Texture } from 'three'
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import type { RoleSnapshot } from '../../domain/interview'
import { campusAppearance } from '../../services/campusAppearance'
import { releaseTextiles } from './face'
import { createParticipant } from './participant'

const cast = ['student-m','student-f','teacher-m','teacher-f']

function release(root: Group) {
  root.traverse(node => {
    if (!(node instanceof Mesh)) return
    if (node instanceof SkinnedMesh) node.skeleton.dispose()
    node.geometry.dispose()
    for (const mat of Array.isArray(node.material) ? node.material : [node.material]) {
      for (const texture of Object.values(mat)) if (texture instanceof Texture) texture.dispose()
      mat.dispose()
    }
  })
}

export function createCampusSkins(lightweight = false) {
  const draco = new DRACOLoader().setDecoderPath(import.meta.env.BASE_URL+'draco/').setWorkerLimit(2)
  const loader = new GLTFLoader().setDRACOLoader(draco)
  const controller = new AbortController()
  const { signal } = controller
  const models = new Map<string, Group>()
  let loading = 0
  let chair: Mesh | undefined

  async function load(key: string, path: string) {
    loading++
    try {
      const url = import.meta.env.BASE_URL + path + '.glb'
      const response = await fetch(url, {signal})
      if (!response.ok) throw new Error(url+' HTTP '+response.status)
      const data = await response.arrayBuffer()
      signal.throwIfAborted()
      const {scene} = await loader.parseAsync(data, import.meta.env.BASE_URL)
      if (signal.aborted) {
        release(scene)
        signal.throwIfAborted()
      }
      models.set(key, scene)
      return scene
    } finally {
      if (--loading === 0 && signal.aborted) draco.dispose()
    }
  }

  async function prepare() {
    const [studio, shell] = await Promise.all([
      load('chair','office/chair'),
      load('room','office/shell'),
      ...cast.map(key => load(key, 'models/'+(lightweight ? 'mobile/'+key : key)).catch(error => {
        if (signal.aborted) throw error
        return load(key, 'models/'+(lightweight ? key : 'mobile/'+key))
      })),
    ])
    const prototype = studio.getObjectByName('Bentwood')
    if (!(prototype instanceof Mesh) || !(prototype.material instanceof MeshStandardMaterial)) {
      throw new Error('Hyper3D 木椅缺失')
    }
    chair = prototype
    chair.visible = false
    return shell
  }

  function createSeat(role: RoleSnapshot) {
    const { model: key, cloth } = campusAppearance(role)
    const model = models.get(key)
    if (!model || !chair || Array.isArray(chair.material)) throw new Error('模型尚未加载')
    const seat = chair.clone()
    seat.material = chair.material.clone()
    seat.material.roughness=.43
    seat.material.envMapIntensity=.92
    seat.userData.castInstance = true
    seat.visible = seat.castShadow = seat.receiveShadow = true
    return { ...createParticipant(model, key, cloth), chair: seat }
  }

  function dispose() {
    releaseTextiles()
    controller.abort()
    for (const template of models.values()) {
      template.removeFromParent()
      release(template)
    }
    models.clear()
    if (!loading) draco.dispose()
  }
  return { prepare, createSeat, dispose }
}
