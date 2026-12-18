import { after, test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import { createServer } from 'vite'
import { Bone, BufferGeometry, Group, MeshStandardMaterial, Skeleton, SkinnedMesh, Vector3 } from 'three'

const root = new URL('../public/',import.meta.url)
const read = path => readFileSync(new URL(path,root))
const server = await createServer({server:{middlewareMode:true,watch:null,hmr:false},optimizeDeps:{noDiscovery:true}})
after(()=>server.close())
const { createParticipant } = await server.ssrLoadModule('/src/components/seminar/participant.ts')
const { seatPath, strideFoot } = await server.ssrLoadModule('/src/components/seminar/seating.ts')
const layouts = JSON.parse(readFileSync(new URL('../src/services/cast.json',import.meta.url)))
const models = ['student-m','student-f','teacher-m','teacher-f']

function readGlb(path) {
  const bytes = read('models/'+path+'.glb')
  assert.equal(bytes.readUInt32LE(8), bytes.length)
  const end = bytes.readUInt32LE(12)+20
  const gltf = JSON.parse(bytes.toString('utf8',20,end))
  function view(id) {
    const {byteLength,byteOffset=0} = gltf.bufferViews[id]
    return bytes.subarray(end+8+byteOffset,end+8+byteOffset+byteLength)
  }
  return {gltf,view}
}

function template(gltf) {
  // Build the actual exported bone hierarchy, without substituting a fixture rig.
  const mesh = new SkinnedMesh(new BufferGeometry(),new MeshStandardMaterial())
  const skin = gltf.skins[0]
  const nodes = gltf.nodes.map((n,i)=>{
    const obj = skin.joints.includes(i)? new Bone() : n.mesh===0 ? mesh : new Group()
    obj.name=n.name
    if(n.rotation)obj.quaternion.fromArray(n.rotation)
    if(n.translation)obj.position.fromArray(n.translation)
    if(n.scale)obj.scale.fromArray(n.scale)
    return obj
  })
  for (const [i,n] of gltf.nodes.entries()) for (const child of n.children??[]) nodes[i].add(nodes[child])
  const body = new Group()
  for (const i of gltf.scenes[0].nodes) body.add(nodes[i])
  body.updateMatrixWorld(true)
  mesh.bind(new Skeleton(skin.joints.map(i=>nodes[i])))
  return body
}

// Count edges by position, ignoring duplicate UV coordinates at texture seams.
// A decimator running on disconnected triangles left visible holes in the hair.
function checkSeams(draco, decoder, mesh, attribute, key) {
  const xyz = new draco.DracoFloat32Array()
  const face = new draco.DracoInt32Array()
  try {
    const points = decoder.GetAttributeByUniqueId(mesh,attribute)
    assert.ok(decoder.GetAttributeFloatForAllPoints(mesh,points,xyz))
    const size = mesh.num_points()
    const indices = new Uint32Array(size)
    let facialPoints = 0
    const vertices = new Map(), edges = new Map()
    for(let i=0; i<size; i++){
      const coords=[0,1,2].map(k=>xyz.GetValue(i*3+k))
      if (Math.abs(coords[0])<.076 && coords[1]>1.64 && coords[1]<1.81 && coords[2]>.05) facialPoints++
      const p=coords.join(',')
      if(!vertices.has(p))vertices.set(p,i)
      indices[i]=vertices.get(p)
    }
    assert.ok(facialPoints >= (key.includes('mobile')?1100:10000), key+' 面部采样过少')
    for(let i=0;i<mesh.num_faces();i++){
      decoder.GetFaceFromMesh(mesh,i,face)
      for(let j=0;j<3;j++){
        const a=indices[face.GetValue(j)], b=indices[face.GetValue((j+1)%3)]
        assert.notEqual(a,b,key+' 退化面')
        const edge=Math.min(a,b)*size+Math.max(a,b)
        edges.set(edge,(edges.get(edge)??0)+1)
      }
    }
    assert.ok(![...edges.values()].includes(1),key+' 存在开口')
  } finally {
    draco.destroy(xyz)
    draco.destroy(face)
  }
}

test('37 个画像全部映射到四套新骨架，手机和桌面网格都可实际解码',async t=>{
  const init = runInNewContext(read('draco/draco_wasm_wrapper.js')+'\nDracoDecoderModule',{console})
  const draco = await init({wasmBinary:read('draco/draco_decoder.wasm')})
  const decoder = new draco.Decoder()
  t.after(()=>draco.destroy(decoder))
  assert.equal(Object.keys(layouts).length,37)
  assert.deepEqual(new Set(Object.values(layouts).map(p=>p.model)),new Set(models))
  for(const [name,{model,cloth}] of Object.entries(layouts)){
    assert.equal(model.split('-')[0], /^stu/i.test(name)?'student':'teacher')
    assert.equal(cloth.length,3)
  }
  for(const key of [...models,...models.map(m=>'mobile/'+m),'rodin-studio']){
    const {gltf,view}=readGlb(key)
    for (const part of gltf.meshes.flatMap(m=>m.primitives)){
      const {bufferView,attributes}=part.extensions.KHR_draco_mesh_compression
      const data = view(bufferView)
      const geom = new draco.Mesh()
      try{
        assert.ok(decoder.DecodeArrayToMesh(data,data.length,geom).ok(),key)
        if(key!=='rodin-studio'){
          checkSeams(draco,decoder,geom,attributes.POSITION,key)
          assert.equal(gltf.skins[0].joints.length,52)
          assert.equal(geom.num_faces(),key.includes('mobile')?35000:122000)
          assert.equal(gltf.meshes[0].name,key.split('/').at(-1))
          for(const name of ['POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0'])
            assert.ok(Number.isInteger(attributes[name]))
        }
        const material=gltf.materials[part.material]
        const map = gltf.textures[material.pbrMetallicRoughness.baseColorTexture.index]
        assert.ok(view(gltf.images[map.source].bufferView).length>1000)
      }finally{draco.destroy(geom)}
    }
  }
})

test('Hyper3D 展品与曲木椅均有来源记录，展品位置留出圆桌通道',()=>{
  const {gltf}=readGlb('rodin-studio')
  const sources=JSON.parse(read('models/rodin-sources.json'))
  assert.deepEqual(gltf.nodes.map(n=>n.name).sort(),Object.keys(sources.objects).sort())
  for(const node of gltf.nodes){
    assert.match(sources.objects[node.name].model,/rodin-hyper3d/)
    if(node.name!=='Bentwood') assert.ok(node.translation[2]<-2)
  }
})

for(const model of models) test(model+' 真人起坐轨迹区分去回，椅子与双脚独立',()=>{
  const {gltf}=readGlb(model)
  const rig=createParticipant(template(gltf),model,[1,1,1])
  const locate = name => rig.object.getObjectByName(name).getWorldPosition(new Vector3())
  const position = fraction => {
    rig.pose(fraction)
    rig.object.updateMatrixWorld(true)
    return locate('Hips')
  }
  const ankleY = ['LeftFoot','RightFoot'].map(n=>locate(n).y)
  function checkDesk(p) {
    for(const side of ['Left','Right']) {
      for(const bone of ['Hand','HandMiddle3','HandIndex3','HandPinky3']){
        const finger=locate(side+bone)
        if(Math.hypot(.975-finger.z,finger.x)<.755)assert.ok(finger.y>.785, side+bone+' 穿过桌面 '+p)
      }
    }
  }
  const height=position(.37).y
  const scale=rig.object.scale.x
  const frames=[]
  let handAtContact = 0
  let minWrist = 10
  let maxLead = 0
  let worst=0, previous
  for(let i=0;i<=100;i++){
    const p=i/100, hip=position(p), path=seatPath(p)
    checkDesk(p)
    frames.push(hip)
    if(i>=48 && i<=65) {
      const wrists = ['RightHand','LeftHand'].map(locate)
      assert.ok(wrists.every(v=>v.z < .17),'下沉时手腕提前向前伸出')
      minWrist=Math.min(minWrist,...wrists.map(v=>v.y))
    }
    if(i>=69 && i<=84) maxLead=Math.max(maxLead,Math.abs(locate('LeftHand').y-locate('RightHand').y))
    if (i===66) handAtContact = locate('RightHand').y
    assert.equal(rig.object.scale.x,scale)
    if(previous)assert.ok(hip.distanceTo(previous)<.05)
    previous=hip
    for(const [index,side] of ['Left','Right'].entries()){
      const sign=index? -1:1
      const goal=strideFoot(p,sign,new Vector3())
      goal.x+=sign*(.103-.025*path.sit)
      goal.y+=ankleY[index]+.003
      goal.z+=.023*path.sit+.202*path.tuck
      worst=Math.max(worst,locate(side+'Foot').distanceTo(goal))
      const knee=locate(side+'Leg')
      assert.ok(knee.y<.69)
    }
  }
  assert.ok(height-frames.at(-1).y>.23)
  assert.ok(seatPath(.37).chair<seatPath(1).chair-.30)
  assert.ok(maxLead>.04 && minWrist<.69, '双手应先自然下垂，坐稳后错开抬起')
  assert.ok(locate('RightHand').z>.18 && locate('LeftHand').z>.18)
  assert.ok(handAtContact < .72, "落座前手臂已提前摆到桌面")
  assert.ok(worst<.001, '足部目标最大误差 '+worst)
  for(let i=100;i>=0;i--){
    const p=i/100
    const pose=rig.pose(p,true)
    rig.object.updateMatrixWorld(true)
    if (p===1 || p===.38) assert.ok(locate('Hips').distanceTo(frames[i])<1e-6)
    if (p===.61) assert.ok(locate('Hips').distanceTo(frames[i])>.012)
    for(const [index,side] of ['Left','Right'].entries()){
      const sign=index?-1:1
      const goal=strideFoot(p,sign,new Vector3(),true)
      goal.x+=sign*(.103-.025*pose.sit)
      goal.y+=ankleY[index]+.003
      goal.z+=.023*pose.sit+.202*pose.tuck
      assert.ok(locate(side+'Foot').distanceTo(goal)<.001)
    }
    if (p<.08) assert.ok(pose.yaw>3)
    assert.equal(rig.object.scale.x,scale)
    checkDesk(p)
  }
})
