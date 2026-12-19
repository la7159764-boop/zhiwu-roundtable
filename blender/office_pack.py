"""Pack Cycles outputs for the stage. Run with Python and ImageMagick."""
from pathlib import Path
import subprocess, struct, json

base = Path(__file__).resolve().parents[1]
out = base/'public/office'
work = base/'artifacts/office'
def webp(src,dest,size,q):
    subprocess.run(['magick',str(src),'-resize',str(size)+'x','-quality',str(q),str(out/dest)],check=True)

for key in ('day','night'):
    webp(work/(key+'.png'),key+'.webp',3072,93)
    webp(work/(key+'.png'),key+'-small.webp',1536,90)
    webp(work/(key+'-probe.png'),key+'-probe.webp',768,88)
    views=[str(work/f'{key}-view-{i:02d}.png') for i in range(16)]
    subprocess.run(['magick','montage',*views,'-tile','4x4','-geometry','+0+0',
                    '-quality','88',str(out/(key+'-views.webp'))],check=True)
webp(base/'src/assets/seminar/hunnan.png','campus.webp',1240,86)

# Preserve the original compressed Bentwood mesh, excluding the four
# discontinued exhibits. They are not part of the consultation room.
raw=(base/'public/models/rodin-studio.glb').read_bytes()
n=struct.unpack_from('<I',raw,12)[0]
j=json.loads(raw[20:20+n])
assert j['nodes'][0]['name']=='Bentwood' and j['images'][0]['bufferView']==1
for k in ['meshes','nodes','materials','images','textures','samplers']:
    j[k]=j[k][:1]
j['scenes'][0]['nodes']=[0]
j['accessors']=j['accessors'][:4]
j['bufferViews']=j['bufferViews'][:2]
size=j['bufferViews'][1]['byteOffset']+j['bufferViews'][1]['byteLength']
j['buffers'][0]['byteLength']=size
binary=raw[n+28:n+28+size]+bytes(-size%4)
js=json.dumps(j,separators=(',',':')).encode()
js+=b' '*(-len(js)%4)
(out/'chair.glb').write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(binary),len(js),b'JSON')+js+
    struct.pack('<I4s',len(binary),b'BIN\0')+binary)
