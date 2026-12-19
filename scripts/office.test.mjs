import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'

const bytes = path => readFileSync(new URL('../public/'+path,import.meta.url))
const office = file => bytes('office/'+file)
function glb(file) {
  const buffer=office(file+'.glb')
  assert.equal(buffer.toString('ascii',0,4),'glTF')
  assert.equal(buffer.readUInt32LE(8),buffer.length)
  const end=20+buffer.readUInt32LE(12)
  const json=JSON.parse(buffer.toString('utf8',20,end))
  return {json,binary:buffer.subarray(end+8)}
}

function size(file){
  const data=office(file+'.webp')
  assert.equal(data.toString('ascii',8,12),'WEBP')
  const f=data.indexOf('VP8 ')
  assert.ok(f>=12)
  return [data.readUInt16LE(f+14)&16383,data.readUInt16LE(f+16)&16383]
}

test('咨询室几何体合批，Draco 可解码且全部顶点都有光照 UV',async()=>{
  const {json,binary}=glb('shell')
  assert.equal(json.meshes.length,1)
  assert.equal(json.meshes[0].primitives.length,1)
  const init=runInNewContext(bytes('draco/draco_wasm_wrapper.js')+'\nDracoDecoderModule',{console})
  const api=await init({wasmBinary:bytes('draco/draco_decoder.wasm')})
  const decoder=new api.Decoder(), mesh=new api.Mesh()
  const prim=json.meshes[0].primitives[0]
  const ext=prim.extensions.KHR_draco_mesh_compression
  const view=json.bufferViews[ext.bufferView]
  const start=view.byteOffset??0
  try {
    assert.ok(decoder.DecodeArrayToMesh(binary.subarray(start,start+view.byteLength),view.byteLength,mesh).ok())
    assert.ok(mesh.num_faces()>0 && mesh.num_faces()<25000)
    const uv=decoder.GetAttributeByUniqueId(mesh,ext.attributes.TEXCOORD_0)
    assert.equal(uv.num_components(),2)
    assert.equal(mesh.num_points(),json.accessors[prim.attributes.TEXCOORD_0].count)
    assert.deepEqual(glb('chair').json.nodes.map(n=>n.name),['Bentwood'])
  } finally { api.destroy(mesh);api.destroy(decoder) }
})

for (const mode of ['day','night']) test(mode+' 单套移动场景不超过 1 MiB，反射图覆盖 16 个全景采样位',()=>{
  assert.deepEqual(size(mode+'-views'),[4*256,4*128])
  assert.deepEqual(size(mode+'-probe'),[768,384])
  assert.deepEqual(size(mode+'-small'),[1536,1536])
  assert.deepEqual(size(mode),[3072,3072])
  const files=['campus.webp','chair.glb','shell.glb',mode+'-small.webp',mode+'-views.webp',mode+'-probe.webp']
  assert.ok(files.reduce((sum,name)=>sum+office(name).length,0)<1024*1024)
})
