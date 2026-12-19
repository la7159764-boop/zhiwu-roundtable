import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { MeshStandardMaterial, ShaderLib, Texture } from 'three'
import { createServer } from 'vite'

const server = await createServer({
  server: { middlewareMode: true, watch: null, hmr: false, ws: false },
  optimizeDeps: { noDiscovery: true },
})
after(() => server.close())
const { bindFace } = await server.ssrLoadModule('/src/components/seminar/face.ts')

function actorShader(model, seated = false) {
  const material = new MeshStandardMaterial()
  const textile = new Texture()
  const expression = bindFace(material, model, [1, 1, 1], textile, seated)
  const shader = { ...ShaderLib.standard, uniforms: {} }
  material.onBeforeCompile(shader)
  assert.equal(shader.uniforms.articulation.value, expression)
  assert.equal(shader.uniforms.textile.value, textile)
  return shader
}

test('皮肤粗糙度的局部响应为原来的十倍，亮斑与暗部均有上限', () => {
  // Read the constants emitted into the actual Three shader.
  const { fragmentShader } = actorShader('student-f')
  const [, base, bias, gain, low, high] = fragmentShader.match(
    /skinRoughness = ([\d.]+)-([\d.]+)\*centerZone\+clamp\(([\d.]+)\*variation,(-[\d.]+),([\d.]+)\)/
  ).map(Number)
  const response = (sample, zone) => base - bias * zone + Math.max(low, Math.min(high, sample * gain))
  for (const zone of [0, 0.5, 1]) {
    const slope = (response(.01, zone) - response(-.01, zone)) / .02
    assert.ok(Math.abs(slope / .08 - 10) < 1e-10)
    assert.ok(response(-1, zone) >= .36 && response(1, zone) <= .63)
  }
})

test('四套人物在蒙皮前记录坐标，光照前应用细节，并保留眼唇和织物', () => {
  for (const model of ['student-m', 'student-f', 'teacher-m', 'teacher-f']) {
    const { vertexShader, fragmentShader, uniforms } = actorShader(model)
    assert.ok(uniforms.faceReference.value.y > 1.6)
    assert.match(vertexShader, /bindPoint = position;[\s\S]+#include <skinning_vertex>/)
    assert.match(fragmentShader, /#include <normal_fragment_maps>[\s\S]+dermis\*gradient[\s\S]+#include <lights_physical_fragment>/)
    assert.match(fragmentShader, /dermis = skin\*\(1\.-max\(eyeGuard,mouthGuard\)\)/)
    assert.match(fragmentShader, /poreFade = 1\.-smoothstep\(.+pixelSize\)/)
  }
})

test('seated actors retain their own eyes and protect hair from cloth tint', () => {
  for (const model of ['student-m', 'student-f', 'teacher-m', 'teacher-f']) {
    const { uniforms, fragmentShader } = actorShader(model, true)
    const { y, z } = uniforms.faceReference.value
    assert.ok(y > 1.07 && y < 1.10 && z > 1.13 && z < 1.16)
    assert.equal(uniforms.seatedRig.value, true)
    assert.match(fragmentShader, /if \(!seatedRig\)[\s\S]+eyeColor/)
    assert.match(fragmentShader, /fabric=garment\*\(1\.-warm\)\*\(1\.-hair\)/)
  }
})
