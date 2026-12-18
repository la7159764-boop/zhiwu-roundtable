import * as THREE from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'

const halfWidth = 5.1
const back = -2.65
const front = 11
const height = 3.02
const windowHalf = 1.035
const plantX = -2.79
const plantZ = -1.72

// The carpet is continuous under the chairs. Bake the broad contact shadows
// into its vertices so only the table and moving seats need live shadows.
function createFloor() {
  const size = 64
  const pixels = new Uint8Array(size * size * 4)
  for (let i = 0; i < size * size; i++) {
    const thread = 215 + ((i * 37 + Math.floor(i / size) * 19) % 39)
    pixels.set([thread, thread, thread, 255], i * 4)
  }
  const weave = new THREE.DataTexture(pixels, size, size)
  weave.wrapS = weave.wrapT = THREE.RepeatWrapping
  weave.repeat.set(halfWidth * 2, front - back)
  weave.magFilter = THREE.LinearFilter
  weave.minFilter = THREE.LinearMipmapLinearFilter
  weave.generateMipmaps = true
  weave.needsUpdate = true

  const geometry = new THREE.PlaneGeometry(halfWidth * 2, front - back, 68, 90)
  geometry.rotateX(-Math.PI / 2).translate(0, 0, (front + back) / 2)
  const { position } = geometry.attributes
  const colors = new Float32Array(position.count * 3)
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i)
    const z = position.getZ(i)
    const edge = Math.min(halfWidth - Math.abs(x), z - back, front - z)
    const shade = 1 - .35 * Math.exp(-Math.max(0, edge) * 5)
      - .46 * Math.exp(-(x * x + z * z) * 1.2)
      - .42 * Math.exp(-((x - plantX) ** 2 + (z - plantZ) ** 2) * 12)
      - .25 * Math.exp(-((Math.abs(x) - 3.7) ** 2 + (z + 2.15) ** 2 * 10))
    colors.fill(shade, i * 3, i * 3 + 3)
  }
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  const floor = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({
    color: '#a79984', vertexColors: true, map: weave, roughness: .96,
  }))
  floor.receiveShadow = true
  return floor
}

// Quarter-sawn oak with long vertical rays on cabinet doors and reveals.
function oakVeneer() {
  const canvas = document.createElement('canvas')
  canvas.width=256
  canvas.height=512
  const ctx=canvas.getContext('2d')!
  const shade=ctx.createLinearGradient(0,0,256,0)
  for (const [i,c] of ['#b88962','#d6b994','#d3ae82','#dec3a1','#b38563'].entries()) shade.addColorStop(i*.25,c)
  ctx.fillStyle=shade
  ctx.fillRect(0,0,256,512)
  for(let i=0;i<450;i++){
    ctx.beginPath()
    const x=(i*83.286)%265-5
    for(let j=0;j<=32;j++)ctx.lineTo(x+Math.cos(j*.196+i*.65)*1.7+Math.sin(x*.056+j*.39)*3,j*16)
    ctx.lineWidth=.3+Math.abs(Math.sin(i*15))*.9
    ctx.strokeStyle=i%2?'#6a3c1c21':'#fffcdf32'
    ctx.stroke()
  }
  const map=new THREE.CanvasTexture(canvas)
  map.colorSpace=THREE.SRGBColorSpace
  map.anisotropy=4
  return map
}

// The cases use baked gradients so the mobile view doesn't need four shadow maps.
function displayLight() {
  const canvas = document.createElement('canvas')
  canvas.width = 384
  canvas.height = 192
  const ctx = canvas.getContext('2d')!
  const falloff = ctx.createRadialGradient(192,22,2,192,40,219)
  falloff.addColorStop(0, '#c0be91')
  falloff.addColorStop(.14, '#75958b')
  falloff.addColorStop(.62, '#385e61')
  falloff.addColorStop(1, '#142d32')
  ctx.fillStyle = falloff
  ctx.fillRect(0,0,384,192)
  const shade = ctx.createLinearGradient(0,0,0,192)
  shade.addColorStop(0,'rgba(0,0,0,.25)')
  shade.addColorStop(.12,'rgba(0,0,0,0)')
  shade.addColorStop(.73,'rgba(0,0,0,.1)')
  shade.addColorStop(1,'rgba(0,0,0,.57)')
  ctx.fillStyle = shade
  ctx.fillRect(0,0,384,192)
  const map = new THREE.CanvasTexture(canvas)
  map.colorSpace = THREE.SRGBColorSpace
  return new THREE.MeshStandardMaterial({map,emissiveMap:map,emissive:0xffffff,roughness:.82})
}

function studioRug() {
  const size=256
  const pixels=new Uint8Array(size*size*4)
  for(let i=0;i<size*size;i++){
    const x=i%size, y=Math.floor(i/size)
    const v=202+((x*479+y*83+x*y*57)%36)+((x^y)&1)*16
    pixels.set([v,v,v,255],i*4)
  }
  const map=new THREE.DataTexture(pixels,size,size)
  map.wrapS=map.wrapT=THREE.RepeatWrapping
  map.repeat.set(3,3)
  map.magFilter=THREE.LinearFilter
  map.minFilter=THREE.LinearMipmapLinearFilter
  map.generateMipmaps=map.needsUpdate=true
  const mesh=new THREE.RingGeometry(0,1.82,96,42).rotateX(-Math.PI/2)
  const points=mesh.getAttribute('position')
  const colors=new Float32Array(points.count*3)
  for(let i=0;i<points.count;i++) {
    const r=Math.hypot(points.getX(i),points.getZ(i))
    const color=(.94-.53*Math.exp(-3*r*r))*(r>1.70?.82:1)
    colors.fill(color,i*3,i*3+3)
  }
  mesh.setAttribute('color',new THREE.BufferAttribute(colors,3))
  return new THREE.Mesh(mesh,new THREE.MeshStandardMaterial({map,color:'#588084',vertexColors:true,roughness:1}))
}

export function createSeminarRoom(campus: THREE.Texture) {
  const room = new THREE.Group()
  const partition = new THREE.Group()
  const ceiling = new THREE.Group()
  const entrance = new THREE.Group()
  room.add(partition, ceiling, entrance, createFloor())

  room.name = 'Rodin studio'
  const carpet = studioRug()
  carpet.position.y = .001
  carpet.receiveShadow = true
  room.add(carpet)
  const border = new THREE.MeshStandardMaterial({color:'#c9b992',roughness:.87})
  for (const radius of [1.68, 1.714, 1.782]) {
    const band = new THREE.Mesh(new THREE.RingGeometry(radius, radius+.008, 96).rotateX(-Math.PI/2), border)
    band.position.y=.002
    room.add(band)
  }

  // Static parts share one draw call per material in each section.
  const batches = new Map<THREE.Group, Map<THREE.Material, THREE.BufferGeometry[]>>()
  let section = room
  function add(geometry: THREE.BufferGeometry, material: THREE.Material) {
    const materials = batches.get(section) ?? new Map<THREE.Material, THREE.BufferGeometry[]>()
    const pieces = materials.get(material) ?? []
    pieces.push(geometry)
    materials.set(material, pieces)
    batches.set(section, materials)
  }
  function panel(w: number, h: number, d: number, x: number, y: number, z: number, material: THREE.Material) {
    add(new THREE.BoxGeometry(w, h, d).translate(x, y, z), material)
  }
  const frames = new THREE.MeshStandardMaterial({ color: '#404b50', metalness: .5, roughness: .4 })
  const plaster = new THREE.MeshStandardMaterial({ color: '#e2e2d9', roughness: .95 })
  const lighting = displayLight()
  const teal = new THREE.MeshStandardMaterial({ color: '#204d51', roughness: .72 })
  const brass = new THREE.MeshStandardMaterial({ color: '#d4a666', metalness: .48, roughness: .42 })
  const felt = new THREE.MeshStandardMaterial({ color: '#9eafb2', roughness: .94 })
  const oak = new THREE.MeshStandardMaterial({ map: oakVeneer(), roughness: .57 })
  const walnut = new THREE.MeshStandardMaterial({ color: '#684131', roughness: .75 })
  const light = new THREE.MeshStandardMaterial({
    color: '#fff4df', emissive: '#ffe5bc', emissiveIntensity: 1.15, roughness: .6,
  })
  const paper = new THREE.MeshStandardMaterial({color:'#efe2bd',roughness:.85})
  const jacket = ['#435d66','#963e2c','#d6ac6c','#2a454b','#b4ada3','#403b32'].map(color=>
    new THREE.MeshStandardMaterial({color,roughness:.8}))
  const depth = front - back
  const centerZ = (front + back) / 2
  panel(halfWidth * 2, height, .12, 0, height / 2, front + .06, plaster)
  for (const side of [-1, 1]) {
    const x = halfWidth * side
    panel(.12, height, depth, x + side * .06, height / 2, centerZ, plaster)
    panel(.09, .085, depth, x - side * .04, .0425, centerZ, frames)
    for (let j = 0; j < 12; j++) {
      panel(.045, 2.85, depth / 12 - .014, x - side * .022, 1.52, back + (j + .5) * depth / 12, felt)
    }
    const pier = halfWidth - windowHalf
    panel(pier, height, .16, side * (windowHalf + pier / 2), height / 2, back + .08, walnut)
    // Twin display bays. Each pair of Rodin exhibits sits directly on its shelf.
    const cx = side * 1.70
    panel(1.26,2.91,.05,cx,1.455,-2.46,teal)
    for (const offset of [-.598,.598]) {
      panel(.075,2.94,.56,cx+offset,1.47,-2.225,oak)
      panel(.012,2.14,.015,cx+offset,.78+1.07,-1.937,brass)
    }
    panel(1.15,.70,.50,cx,.35,-2.23,walnut)
    for (const d of [-1,1]) {
      panel(.549,.62,.026,cx+d*.28,.374,-1.962,teal)
      for (const edge of [-1,1]) {
        panel(.017,.56,.014,cx+d*.28+edge*.231,.375,-1.944,teal)
        panel(.477,.018,.014,cx+d*.28,.375+edge*.27,-1.944,teal)
      }
      add(new THREE.CylinderGeometry(.015,.013,.036,16).rotateX(Math.PI/2)
        .translate(cx+d*.072,.575,-1.932),brass)
      add(new THREE.SphereGeometry(.022,16,10).translate(cx+d*.072,.575,-1.91),brass)
    }
    for (const y of [.79,1.39,2.02,2.75]) {
      panel(1.17,.054,.585,cx,y-.027,-2.22,oak)
      panel(1.17,.012,.016,cx,y-.03,-1.925,brass)
      if (y>.8) {
        const low = y<1.5 ? .79 : y<2.2 ? 1.39 : 2.02
        add(new THREE.PlaneGeometry(1.15,y-low).translate(cx,(y+low)*.5,-2.428),lighting)
        panel(1.09,.011,.04,cx,y-.059,-2.06,light)
        panel(1.10,.009,.016,cx,y-.059,-1.936,light)
        for (const dx of [-.3,.3]) {
          add(new THREE.CylinderGeometry(.055,.055,.015,24).translate(cx+dx,y-.062,-2.12),brass)
          add(new THREE.CylinderGeometry(.046,.046,.01,24).translate(cx+dx,y-.07,-2.12),light)
        }
      }
    }
    for(let i=0;i<4;i++) panel(.04,2.95,.07,side*(2.38+i*.069),1.475,-2.38,oak)
    let cursor = .52
    for (let i=0;i<10;i++) {
      const h=.235+.015*((i*13+side+1)%9)
      const w=.048+.009*((i*7+3)%5)
      const x=cx+side*(cursor-w*.5)
      const y=2.02+h*.5
      const z=-2.225+.014*Math.sin(i*5)
      const cover=jacket[(i*5+side+1)%jacket.length]
      panel(w-.005,h-.01,.19,x,y,z,paper)
      panel(w,h,.018,x,y,z+.098,cover)
      for(const edge of [-1,1]) panel(.006,h,.195,x+edge*(w/2-.003),y,z,cover)
      for(const dy of [.032,.046,h-.027])panel(w-.009,.004,.003,x,2.02+dy,z+.108,brass)
      panel(w*.62,h*.18,.003,x,2.02+h*.63,z+.108,i%2?paper:brass)
      cursor-=w+.004
    }
    panel(.014,.184,.162,cx+side*cursor,2.112,-2.205,brass)
    for(let i=0;i<3;i++){
      const x=cx-side*.375+.012*Math.cos(i)
      const y=2.046+i*.052
      panel(.30-i*.02,.046,.233,x,y,-2.204,paper)
      for (const dy of [-.023,.023]) panel(.31-i*.02,.006,.235,x,y+dy,-2.204,jacket[i])
      panel(.31-i*.02,.052,.013,x,y,-2.082,jacket[i])
      panel(.143,.007,.004,x,y,-2.074,brass)
    }
  }

  // A recessed picture window with a solid sill and a clear central pane.
  section = partition
  const sill = .52
  const lintel = 2.76
  const glass = new THREE.MeshStandardMaterial({
    color: '#cbdeec', roughness: .17, metalness: .25, transparent: true, opacity: .12, depthWrite: false,
  })
  panel(windowHalf * 2, sill, .25, 0, sill / 2, back + .115, plaster)
  panel(windowHalf * 2 + .08, .046, .36, 0, sill, back + .16, oak)
  panel(windowHalf * 2, height - lintel, .25, 0, (height + lintel) / 2, back + .115, plaster)
  for (const y of [sill + .035, lintel - .025]) panel(windowHalf * 2, .055, .12, 0, y, back + .04, frames)
  for (const x of [-windowHalf, windowHalf]) {
    panel(.043, lintel - sill, .11, x, (sill + lintel) / 2, back + .04, frames)
  }
  add(new THREE.PlaneGeometry(windowHalf * 2, lintel - sill)
    .translate(0, (sill + lintel) / 2, back), glass)

  // Arched oak reveal cut from the back wall, with a thin inset bronze rim.
  const arch = new THREE.Shape()
  arch.moveTo(-windowHalf,1.71)
  arch.absarc(0,1.71,windowHalf,Math.PI,0,true)
  arch.lineTo(windowHalf,2.83)
  arch.lineTo(-windowHalf,2.83)
  arch.closePath()
  add(new THREE.ExtrudeGeometry(arch,{depth:.12,bevelEnabled:false,curveSegments:36})
    .translate(0,0,back+.03),oak)
  add(new THREE.TorusGeometry(windowHalf,.029,8,64,Math.PI).translate(0,1.71,back+.16),brass)
  for(const x of [-windowHalf,windowHalf]) {
    panel(.066,1.25,.23,x,1.105,back+.048,oak)
    panel(.017,1.20,.03,x,1.115,back+.16,brass)
  }

  // Ceramic succulents at the window give the room a near-field depth cue.
  const leafMat = ['#395d43','#6c8b58','#95ae76'].map(color=>new THREE.MeshStandardMaterial({color,roughness:.69}))
  for (const side of [-1,1]) {
    const x=side*.51, z=-2.442
    add(new THREE.CylinderGeometry(.091,.065,.142,32).translate(x,.614,z),plaster)
    add(new THREE.TorusGeometry(.09,.008,8,32).rotateX(Math.PI/2).translate(x,.685,z),paper)
    add(new THREE.CylinderGeometry(.083,.082,.014,32).translate(x,.682,z),walnut)
    for(let i=0;i<22;i++){
      const r=i/22
      const leaf=new THREE.SphereGeometry(1,9,8)
      leaf.scale(.021+.012*r,.116-.028*r,.014)
      leaf.translate(0,.103,0).rotateX(.18+1.25*r).rotateY(side*2.4*i)
      add(leaf.translate(x,.681,z),leafMat[i%3])
    }
  }

  // Preserve the photo's 2:1 aspect. The two wings meet the front elevation
  // at right angles with matching edge UVs, even at the widest orbit.
  const facade = new THREE.MeshBasicMaterial({ map: campus, toneMapped: false })
  const courtyard = new THREE.MeshBasicMaterial({ color: '#cdd3d7', toneMapped: false })
  const span = 42
  const farZ = -33
  const elevation = 2.50
  add(new THREE.PlaneGeometry(span, span / 2).translate(0, elevation, farZ), facade)
  for (const side of [-1, 1]) {
    const wing = new THREE.PlaneGeometry(span, span / 2)
    const { uv } = wing.attributes
    for (let i = 0; i < uv.count; i++) uv.setX(i, 1 - uv.getX(i))
    add(wing.rotateY(-side * Math.PI / 2).translate(side * span / 2, elevation, farZ + span / 2), facade)
  }
  add(new THREE.PlaneGeometry(span, span).rotateX(-Math.PI / 2)
    .translate(0, elevation - span / 4, farZ + span / 2), courtyard)

  // Light selected upper-floor windows in the original Hunnan facade at dusk.
  const windows = new THREE.MeshBasicMaterial({
    color: '#ffd798', toneMapped: false, transparent: true, depthWrite: false, opacity: .45,
  })
  for (const side of [-1, 1]) {
    for (let row = 0; row < 4; row++) {
      for (let i = 0; i < 10; i++) {
        if ((i * 7 + row * 3 + side * 2 + 10) % 11 > 2) continue
        const x = side * (4.40 + i * 1.091)
        const y = elevation + 2.26 - 1.34 * row
        for (const dx of [-.155, .155]) {
          add(new THREE.PlaneGeometry(.276, .47).translate(x + dx, y, farZ + .02), windows)
        }
      }
    }
  }

  section = ceiling
  panel(2 * halfWidth, .08, depth, 0, height + .04, centerZ, walnut)
  for (let i = -31; i <= 31; i++) panel(.11, .072, depth, .16 * i, height - .036, centerZ, oak)
  for (const x of [-3.36, -1.12, 1.12, 3.36]) {
    panel(.085, .024, depth - .8, x, height - .083, centerZ, frames)
    panel(.056, .006, depth - .86, x, height - .098, centerZ, light)
  }
  // Recess the entry portal into the side walls, outside the orbit envelope.
  section = entrance
  for (const side of [-1, 1]) {
    panel(.31, height, .45, side * (halfWidth - .15), height / 2, 5.85, oak)
    panel(.032, 2.76, .04, side * (halfWidth - .31), 1.4, 5.85, light)
  }
  panel(halfWidth * 2, .16, .45, 0, 2.86, 5.85, oak)

  section = room
  const books = ['#345668', '#ded5bd', '#945744', '#798a85', '#bb9869', '#46494c']
    .map(color => new THREE.MeshStandardMaterial({ color, roughness: .85 }))
  for (const side of [-1, 1]) {
    const x = side * 3.76
    panel(2.02, .68, .49, x, .34, -2.26, walnut)
    for (let i = 0; i < 4; i++) {
      const doorX = x + (i - 1.5) * .5
      panel(.493, .59, .035, doorX, .365, -2.006, oak)
      panel(.092, .014, .025, doorX, .61, -1.978, frames)
    }
    for (const dx of [-.99, 0, .99]) panel(.036, 2.21, .412, x + dx, 1.775, -2.29, oak)
    for (let row = 0; row <= 5; row++) {
      const y = .68 + row * .44
      panel(2.02, .036, .43, x, y, -2.28, oak)
      if (row > 0) panel(1.94, .008, .012, x, y - .022, -2.09, light)
      if (row === 5) continue
      for (const bay of [-1, 1]) {
        const start = x + bay * .495
        const count = 9 + (row * 5 + bay * 3 + side + 7) % 8
        for (let i = 0; i < count; i++) {
          const n = (i * 47 + row * 17 + side * 7 + bay * 21 + 120) % 73
          const h = .208 + n * .0017
          panel(.044, h, .19, start + bay * (.445 - i * .048), y + .018 + h / 2,
            -2.205 - .006 * (n % 5), books[n % books.length])
        }
        if (count < 13) {
          for (let i = 0; i < 3; i++) {
            panel(.265, .037, .19, start - bay * .29, y + .037 + i * .037, -2.23, books[(i + row) % books.length])
          }
        }
      }
    }
  }

  // A ceramic planter and arching leaves soften one edge of the glazing.
  add(new THREE.CylinderGeometry(.208, .157, .42, 32).translate(plantX, .21, plantZ), plaster)
  add(new THREE.CylinderGeometry(.19, .19, .015, 32).translate(plantX, .425, plantZ), walnut)
  const foliage = ['#396052', '#537961', '#718d65'].map(color =>
    new THREE.MeshStandardMaterial({ color, side: THREE.DoubleSide, roughness: .64 }))
  for (let i = 0; i < 30; i++) {
    const leaf = new THREE.PlaneGeometry(1, 1, 2, 10)
    const { position, uv } = leaf.attributes
    const length = .46 + i * .021
    const reach = .5 - i * .012
    for (let j = 0; j < position.count; j++) {
      const t = uv.getY(j)
      const w = uv.getX(j) - .5
      const width = .13 * Math.sin(t * Math.PI)
      position.setXYZ(j, w * width, length * t - reach * t ** 3, reach * (t + .15) + width * Math.abs(w) * .46)
    }
    leaf.computeVertexNormals()
    add(leaf.rotateY(i * 2.4).translate(plantX, .43, plantZ), foliage[i % foliage.length])
  }

  const sign = document.createElement('canvas')
  sign.width = 1024
  sign.height = 256
  const ink = sign.getContext('2d')!
  ink.fillStyle = '#143954'
  ink.fillRect(0, 0, 1024, 256)
  ink.fillStyle = '#f7efd9'
  ink.font = '64px serif'
  ink.textAlign = 'center'
  ink.fillText('自强不息　知行合一', 512, 150)
  const inscription = new THREE.CanvasTexture(sign)
  inscription.colorSpace = THREE.SRGBColorSpace
  panel(.055, .56, 2.06, -5.026, 1.62, -.6, oak)
  add(new THREE.PlaneGeometry(2, .5).rotateY(Math.PI / 2).translate(-4.995, 1.62, -.6),
    new THREE.MeshStandardMaterial({ map: inscription, roughness: .8 }))

  for (const [group, materials] of batches) {
    for (const [material, parts] of materials) {
      const normalized = parts.map(g => g.index ? g.toNonIndexed() : g)
      const geometry = mergeGeometries(normalized)
      for (const item of normalized) item.dispose()
      group.add(new THREE.Mesh(geometry, material))
      for (const part of parts) if (part.index) part.dispose()
    }
  }

  function setNight(dark: boolean) {
    facade.color.set(dark ? '#405684' : '#f0f4f8')
    courtyard.color.set(dark ? '#30394f' : '#cdd3d7')
    lighting.emissiveIntensity = dark ? .56 : .10
    windows.visible = dark
    glass.opacity = dark ? .17 : .12
    light.emissiveIntensity = dark ? 1.85 : 1.15
  }
  setNight(false)
  return { room, partition, ceiling, entrance, setNight }
}
