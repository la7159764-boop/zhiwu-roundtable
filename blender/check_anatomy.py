"""Audit the packed masters and step each independent cloth simulation."""
from pathlib import Path
import bpy
import json
import numpy as np

records=[]
links=json.loads(Path("blender/articulations.json").read_text('utf8'))
for file in sorted(Path('blender/fullbody').glob('*.blend')):
    bpy.ops.wm.open_mainfile(filepath=str(file.resolve()), load_ui=False, use_scripts=False)
    scene=bpy.context.scene
    objects=scene.objects
    bones=objects['Anatomy'].data.bones
    assert len(bones)==243 and all(row['driver'] in bones for row in links)
    assert sum(len(bone.get('connections','').splitlines()) for bone in bones)==len(links)
    garment=objects['Garment']
    assert garment.data!=objects['Dermis'].data
    assert garment.modifiers['Fabric thickness'].thickness>.0017
    cloth=garment.modifiers['Tailoring']
    assert cloth.collision_settings.use_collision and cloth.collision_settings.use_self_collision
    assert objects['Dermis'].modifiers['Body collision'].show_viewport
    assert objects['Dermis'].collision.thickness_outer>.0029
    for name in ['Eyes','Teeth','Tongue','Hair','Brows','Lashes','Dermis','Garment','Shoes']:
        obj=objects[name]
        assert obj.find_armature()==objects['Anatomy']
        assert obj.data.uv_layers.active
        images=[n.image for n in obj.active_material.node_tree.nodes if n.type=='TEX_IMAGE']
        assert images and all(img.packed_file for img in images)
    shapes=objects['Dermis'].data.shape_keys.key_blocks
    assert all(k.value==0 for k in list(shapes)[1:]), [(k.name,k.value) for k in shapes]
    assert len(shapes)==17
    for frame in range(1,6):
        scene.frame_set(frame)
        evaluated=garment.evaluated_get(bpy.context.evaluated_depsgraph_get())
        positions=np.empty(len(evaluated.data.vertices)*3,dtype='f')
        evaluated.data.vertices.foreach_get('co',positions)
        assert np.isfinite(positions).all()
        if frame==1: start=positions.reshape(-1,3).copy()
    shift=np.linalg.norm(positions.reshape(-1,3)-start,axis=1)
    assert shift.max()>1e-7 and shift.max()<.1, (file,shift.max())
    row={'name':file.stem,'armature':len(bones),'mapped_connections':len(links),
         'skin_shape_keys':len(shapes)-1,'cloth_mm':round(garment.modifiers['Fabric thickness'].thickness*1000,2),
         'simulated_frames':frame,'cloth_max_displacement_mm':round(float(shift.max())*1000,2),
         'eye_spacing_mm':round((bones['eye.L'].head_local-bones['eye.R'].head_local).length*1000,1)}
    for tier in ['desktop','mobile']:
        path=Path('public/anatomy')/('mobile' if tier=='mobile' else '')/(file.stem+'.glb')
        with path.open('rb') as f:
            size=int.from_bytes(f.read(20)[12:16],'little')
            doc=json.loads(f.read(size))
        row[tier+'_triangles']=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives'])
    records.append(row)
    print(row,flush=True)
assert len(records)==4
Path('deliverables/anatomy/audit.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')
