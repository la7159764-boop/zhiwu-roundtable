"""Build the consulting room and its Cycles light field. Run from the repository root."""
from pathlib import Path
from math import radians, sin, cos, pi
from mathutils import Vector
import random, sys, bpy

root = Path(__file__).resolve().parents[1]
out = root / "public/office"
tmp = root / "artifacts/office"
for d in (out,tmp): d.mkdir(parents=True, exist_ok=True)
random.seed(19)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.cycles.max_bounces=5
scene.cycles.diffuse_bounces=3
scene.cycles.use_denoising=True
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.035
prefs=bpy.context.preferences.addons['cycles'].preferences
for backend in ['OPTIX','CUDA']:
    try:
        prefs.compute_device_type=backend
        prefs.refresh_devices()
        if any(dev.type==backend for dev in prefs.devices):
            for dev in prefs.devices: dev.use=dev.type==backend
            scene.cycles.device='GPU'
            break
    except TypeError: pass
scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Sky')
scene.world.color=(.08,.10,.14)
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.film_transparent=False
def rgb(h):
    return tuple((i/255)**2.2 for i in bytes.fromhex(h))+(1,)
def material(name,tone,emit=0,grain=False):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=rgb(tone)
    nodes,links=m.node_tree.nodes,m.node_tree.links
    p=nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=rgb(tone)
    p.inputs['Roughness'].default_value=.65
    if emit:
        p.inputs['Emission Color'].default_value=rgb(tone)
        p.inputs['Emission Strength'].default_value=emit
    if grain:
        pos=nodes.new('ShaderNodeNewGeometry')
        stretch=nodes.new('ShaderNodeVectorMath')
        stretch.operation='MULTIPLY'
        stretch.inputs[1].default_value=(18,18,1.8)
        noise=nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=4
        ramp=nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color=tuple(c*.34 for c in rgb(tone)[:3])+(1,)
        ramp.color_ramp.elements[1].color=tuple(c*1.65 for c in rgb(tone)[:3])+(1,)
        links.new(pos.outputs['Position'],stretch.inputs[0])
        links.new(stretch.outputs[0],noise.inputs[0])
        links.new(noise.outputs[0],ramp.inputs[0])
        links.new(ramp.outputs[0],p.inputs['Base Color'])
    return m
oak=material('Smoked oak','966244',grain=True)
nut=material('Walnut','543425',grain=True)
ivory=material('Limewash','ecdcc1')
linen=material('Linen','efe3cd')
black=material('Charcoal','302e2b')
gold=material('Satin brass','c59046')
teal=material('Deep eucalyptus','254747')
sea=material('Celadon','709388')
clay=material('Terracotta','b45f3e')
earth=material('Loam','493726')
lamp=material('Light diffuser','ffda94',3)
strip=material('Shelf lighting','ffcc84',5)
plant=[material('Foliage',s) for s in ('284c32','40724e','6b954e')]
floor=material('Warm stone','b5a48b')
cover=[teal,clay,black,ivory,sea,nut]
objects=[]
def finish(o,m,name):
    o.name=name
    o.data.materials.append(m)
    objects.append(o)
    return o
def box(x,y,z,w,d,h,m,name='Cabinet',bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
    o=bpy.context.object
    o.dimensions=(w,d,h)
    if bevel:
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        b=o.modifiers.new('Edge','BEVEL')
        b.width=bevel
        b.segments=3
        bpy.ops.object.modifier_apply(modifier=b.name)
    return finish(o,m,name)
def cyl(x,y,z,r,h,m,top=None,name='Detail',n=24):
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=top if top!=None else r,depth=h,location=(x,y,z))
    return finish(bpy.context.object,m,name)
def plate(x,y,z,r,m):
    o=cyl(x,y,z,r,.008,m)
    o.rotation_euler.x=pi/2
    return o
def light(name,pos,target,energy,tint,size,sy=0):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=energy
    data.color=rgb(tint)[:3]
    data.size=size
    if sy: data.shape='RECTANGLE';data.size_y=sy
    ob=bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    ob.location=pos
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return data
def painting(x,y,z,w,h,certificate=False):
    box(x,y,z,w,.052,h,nut,'Frame')
    box(x,y-.028,z,w-.035,.014,h-.035,gold)
    box(x,y-.04,z,w-.061,.012,h-.061,linen)
    if certificate:
        plate(x,y-.052,z+h*.255,h*.061,gold)
        plate(x,y-.059,z+h*.255,h*.044,linen)
        plate(x,y-.066,z+h*.255,h*.034,gold)
        for k in (-1,1):
            box(x+k*w*.29,y-.054,z+h*.26,w*.206,.006,.007,gold)
            box(x+k*w*.225,y-.058,z-h*.26,w*.165,.008,.006,nut)
        for i in range(13):
            box(x+(i-6)*.036,y-.056,z+.061,.026,.008,.035 if i%4 else .029,black)
        for i in range(5):
            box(x,y-.052,z-.012-.023*i,w*(.51 if i==4 else .66),.006,.004,nut)
        plate(x,y-.062,z-h*.26,.039,clay)
    else:
        # Cut-paper mountain silhouettes and a vermilion sun.
        plate(x+w*.17,y-.054,z+h*.145,h*.118,clay)
        for k,m in enumerate([sea,teal,nut]):
            verts=[]; faces=[]
            for i in range(41):
                t=i/40
                u=x+(t-.5)*w*.79
                v=z+h*(.085*sin(t*7+1.3*k)+.04*sin(t*12+3*k)+.008*sin(52*t)-.104*k)
                v=max(z-h*.358,v)
                verts += [(u,y-.061-.007*k,z-h*.36),(u,y-.061-.007*k,v)]
                if i: faces.append((2*i-2,2*i,2*i+1,2*i-1))
            mesh=bpy.data.meshes.new('Mountain')
            mesh.from_pydata(verts,[],faces)
            ob=bpy.data.objects.new('Layers',mesh)
            scene.collection.objects.link(ob)
            finish(ob,m,'Hills')
def pot(x,y,z,s):
    cyl(x,y,z+s*.113,s*.107,s*.226,ivory,s*.14,'Stoneware')
    cyl(x,y,z+s*.23,s*.135,s*.024,earth)
    for i in range(25):
        a=i*2.4
        l=s*(.18+.15*random.random())
        t=.35+.98*i/25
        bpy.ops.mesh.primitive_uv_sphere_add(segments=9,ring_count=6,location=(x+l*sin(t)*cos(a),y+l*sin(t)*sin(a),z+.202*s+l*cos(t)))
        o=bpy.context.object
        o.scale=(s*.052,s*.012,l)
        o.rotation_euler=(0,t,a)
        finish(o,plant[i%3],'Leaf')
def books(x,y,z,count,files=False):
    for i in range(count):
        w=.064 if files else random.uniform(.032,.071)
        h=.327 if files else random.uniform(.23,.365)
        m=[sea,ivory,teal][(i//3)%3] if files else cover[random.randint(0,5)]
        box(x+w/2,y,z+h/2,w-.003,.207,h,m,'Binder' if files else 'Book')
        box(x+w/2,y-.106,z+h*.66,w*.64,.006,.11 if files else .045,linen if m!=ivory else gold)
        if files: plate(x+w/2,y-.108,z+.061,.010,black)
        else: box(x+w/2,y-.108,z+.027,w*.92,.004,.009,gold)
        x+=w
def desk_lamp(x,y,z):
    cyl(x,y,z+.018,.15,.036,nut,.14)
    cyl(x,y,z+.044,.116,.018,gold)
    cyl(x,y,z+.24,.021,.41,gold)
    cyl(x,y,z+.455,.226,.236,lamp,.155,'Linen lamp',40)
    cyl(x,y,z+.574,.157,.012,gold)
    cyl(x,y,z+.332,.227,.012,gold)
    cyl(x,y,z+.598,.021,.045,gold)
    light('Reading pool',(x,y,z+.302),(x,y,z),13,'ffba72',.29)
    light('Lamp bounce',(x,y,z+.60),(x,y+.15,z+1),10,'ffbe72',.255)
# Inside: width 10.4m, glazing at y=2.7, camera side open to 11m.
box(0,-4.2,-.045,10.6,14.1,.09,floor,'Floor')
box(0,-4.2,3.23,10.6,14.1,.12,ivory,'Ceiling')
box(0,-11.21,1.59,10.6,.12,3.2,teal,'Door wall')
for side in [-1,1]:
    box(side*5.24,-4.2,1.6,.12,14,3.2,ivory,'Side wall')
    box(side*3.15,2.81,1.59,4.2,.14,3.2,ivory,'Window return')
    box(side*5.135,-4.18,.48,.09,13.8,.96,teal,'Wainscot')
    box(side*5.11,-4.18,.96,.14,13.8,.04,nut)
    box(side*5.10,-4.18,.07,.14,13.8,.13,nut)
    for i in range(5):
        box(side*5.155,1.45-2.58*i,2.1,.065,.092,2.1,oak)
    for i in range(3):
        x=side*5.127
        y=.54-2.58*i
        box(x,y,1.89,.08,1.28,1.31,nut)
        box(x-side*.05,y,1.89,.03,1.19,1.22,linen)
        for k in range(3):
            box(x-side*(.071+.014*k),y+.27*(k-1),1.80+.12*(k%2),.018,.215,.62+.19*(k%2),[sea,clay,teal][k])
        light('Wall wash',(side*4.57,y,2.98),(x,y,1.78),38,'ffddaa',.52)
    # Two soft waiting seats. Keep orbit and dolly paths clear.
    for i in [-1,1]:
        for j in [-1,1]:
            cyl(side*4.72+i*.20,.24+j*.61,.105,.039,.21,nut)
    box(side*4.76,.24,.225,.64,1.62,.141,nut,'Bench plinth',.031)
    box(side*4.76,.24,.375,.665,1.64,.197,sea,'Upholstery',.063)
    box(side*5.035,.24,.672,.17,1.61,.553,teal,'Back',.073)
    for j in [-1,1]:
        box(side*4.8,.24+j*.735,.536,.588,.147,.323,sea,'Armrest',.06)
        ob=box(side*4.839,.24+j*.414,.661,.227,.41,.419,linen if j==1 else clay,'Cushion',.092)
        ob.rotation_euler=(.13*j,-.19*side,.09*j)
    # Quiet work alcoves and long timber pelmets.
    box(side*4.97,-4.23,3.015,.44,13.9,.265,nut)
    box(side*4.77,-4.23,2.872,.036,13.9,.016,strip)
    box(side*1.063,2.5,1.51,.123,.4,3.02,nut)
    box(side*.99,2.48,1.65,.032,.127,2.27,gold)
    for i in range(8):
        box(side*(2.43+i*.067),2.562,1.55,.038,.11,3.1,oak)
    # Low cabinets.
    x=side*1.75
    box(x,2.41,.072,1.25,.47,.144,nut)
    box(x,2.385,.452,1.362,.608,.684,oak)
    for k in [-1,1]:
        cx=x+k*.331
        box(cx,2.068,.456,.649,.034,.631,teal)
        box(cx,2.034,.626,.166,.028,.016,gold)
        for sign in [-1,1]:
            box(cx+sign*.277,2.045,.456,.021,.018,.56,teal)
            box(cx,2.045,.456+sign*.268,.557,.018,.021,teal)
    box(x,2.366,.803,1.41,.68,.058,nut,bevel=.012)
    box(x,2.032,.813,1.376,.012,.008,gold)
    pot(side*3.21,1.94,0,1.50)
    for k in range(3):
        box(side*3.97,2.47,.436+.74*k,1.47,.5,.05,oak)
        books(side*3.97-.64,2.434,.461+.74*k,13,k==1)
    for k in [-1,1]:box(side*3.97+k*.743,2.47,1.59,.052,.5,3.18,nut)
    light('Alcove',(side*3.94,2.04,2.78),(side*3.94,2.44,1.0),46,'ffd598',1.04,.22)
box(0,2.75,.30,2.20,.15,.6,teal)
box(0,2.57,.615,2.21,.52,.067,oak)
box(0,2.72,2.99,2.27,.18,.4,ivory)
box(0,2.51,2.756,2.23,.32,.15,nut)
for i in range(6):
    ob=box(0,2.56,2.646-i*.061,2.025,.065,.012,oak,'Blind')
    ob.rotation_euler.x=-.35
for x in (-.822,.822):
    box(x,2.6,1.68,.024,.055,2.15,nut)
    box(x,2.57,1.68,.009,.009,2.15,gold)
box(0,2.6,2.19,2.02,.07,.034,black)
# Left: framed accreditation, warm linen light, appointment files.
painting(-1.728,2.71,1.927,.932,.695,True)
desk_lamp(-1.50,2.293,.832)
books(-2.254,2.346,.832,6,True)
# Right: art, plant and file trays.
painting(1.741,2.71,1.895,.975,1.046)
pot(1.966,2.33,.832,.872)
for k in range(3):
    box(1.455,2.365,.848+k*.059,.393,.28,.035,linen)
    box(1.455,2.363,.869+k*.059,.404,.286,.008,[clay,teal,nut][k])
for side in [-1,1]:
    x=1.74*side
    box(x,2.48,2.75,.81,.19,.048,nut)
    box(x,2.415,2.718,.682,.04,.021,strip)
    light('Art wash',(x,2.349,2.688),(x,2.73,1.85),26,'ffdc9c',.74,.12)
    for y in [-1,-4,-7,-10]:
        cyl(side*2.17,y,3.14,.121,.034,gold)
        cyl(side*2.17,y,3.11,.086,.032,lamp)
        light('Ceiling',(side*2.17,y,3.07),(side*2.17,y,0),48,'ffe1b6',.29)
for i in range(9):
    box(0,1.88-1.5*i,3.092,9.54,.075,.139,oak)
sun=light('Window',(0,2.89,1.7),(0,-1.5,.68),325,'d6ebff',1.98,2.02)
key=light('Overhead',(0,-.60,2.96),(0,0,0),133,'ffecd5',2.75,1.45)
bpy.ops.object.light_add(type='SUN', location=(2,5,7))
day=bpy.context.object
day.rotation_euler=Vector((-.46,-1,-.46)).to_track_quat('-Z','Y').to_euler()
day.data.energy=4.2
day.data.angle=.093
day.data.color=rgb('ffdfa9')[:3]
bpy.ops.object.camera_add(location=(0,-3.95,2.27))
cam=bpy.context.object
scene.camera=cam
cam.rotation_euler=(Vector((0,0,.98))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=24.2
def theme(night):
    sun.energy=24 if night else 218
    sun.color=rgb('668dff' if night else 'd6ebff')[:3]
    key.energy=32 if night else 78
    day.data.energy=0 if night else 6.5
    scene.world.color=(.014,.028,.073) if night else (.11,.18,.31)
    scene.view_settings.exposure=-1.49 if night else -.63
def render(name,w,h):
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.filepath=str(tmp/(name+'.png'))
    bpy.ops.render.render(write_still=True)
theme(False)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(tmp/'office.blend'),compress=True)
render('check',880,820)

# Each texel stores Cycles direct irradiance, secondary bounces, material
# colour, contact shadow and emission. Unwrap the actual room only once.
bpy.ops.object.select_all(action='DESELECT')
for ob in objects: ob.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
bpy.ops.object.join()
room=bpy.context.object
room.name='ConsultationOffice'
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
mesh=room.data
# Allocate most of the atlas to the visible feature wall, rather than the
# outside faces of long structural panels.
original=[v.co.copy() for v in mesh.vertices]
for vertex in mesh.vertices:
    v=vertex.co
    if v.y<1.58: v.y=1.58+(v.y-1.58)*.26
    if abs(v.x)>2.6: v.x=(2.6+(abs(v.x)-2.6)*.61)*(1 if v.x>0 else -1)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=radians(65),island_margin=.0018,margin_method='ADD',scale_to_bounds=True)
bpy.ops.object.mode_set(mode='OBJECT')
for vertex,p in zip(mesh.vertices,original): vertex.co=p
mesh.update()
print('UNWRAPPED',len(mesh.loop_triangles),len(mesh.uv_layers),flush=True)
if not mesh.uv_layers: raise ValueError("missing UV")
targets=[]
for m in mesh.materials:
    nodes=m.node_tree.nodes
    t=nodes.new('ShaderNodeTexImage')
    nodes.active=t
    targets.append(t)
def write(img,name):
    img.save_render(filepath=str(tmp/(name+'.png')),scene=scene)
for night in (False,True):
    name='night' if night else 'day'
    theme(night)
    cam.data.type='PANO'
    cam.data.panorama_type='EQUIRECTANGULAR'
    cam.location=(0,0,1.12)
    cam.rotation_euler=(pi/2,0,0)
    scene.cycles.samples=28
    render(name+'-probe',1536,768)
    scene.cycles.samples=26
    atlas=bpy.data.images.new(name, width=3072, height=3072, float_buffer=True,alpha=False)
    for node in targets: node.image=atlas
    bpy.context.view_layer.objects.active=room
    bpy.ops.object.bake(type='COMBINED',pass_filter={'DIRECT','INDIRECT','DIFFUSE','EMIT'},
                        use_clear=True,margin=6,margin_type='EXTEND')
    write(atlas,name)
    print('BAKED',name,flush=True)
    for node in targets: node.image=None
    bpy.data.images.remove(atlas)
mesh.materials.clear()
bpy.ops.export_scene.gltf(filepath=str(out/'shell.glb'), export_format='GLB',use_selection=True,
    export_materials='NONE',export_animations=False,export_texcoords=True,export_normals=True,
    export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,
    export_draco_position_quantization=16,export_draco_texcoord_quantization=16)
