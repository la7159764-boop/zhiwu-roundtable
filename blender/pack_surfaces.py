"""Pack the licensed surface maps for WebGL. No network access at runtime."""
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1]
source=root/'artifacts/materials'
dest=root/'public/surfaces'
dest.mkdir(parents=True,exist_ok=True)

def encode(name,*args,quality=82):
    subprocess.run(['magick',*args,'-quality',str(quality),str(dest/(name+'.webp'))],cwd=source,check=True)

# The rug's loop relief is in red, roughness in green and lightness in blue.
def channel(file, size, comp=None):
    return ['(',file+'.jpg','-resize',size+'!',*(['-channel',comp,'-separate','+channel'] if comp else ['-colorspace','Gray']),')']
def rgb(*layers):
    return sum(layers,[])+['-combine','-set','colorspace','sRGB']

encode('rug',*rgb(channel('wool_boucle_nor_gl','256x256','R'),channel('wool_boucle_arm','256x256','G'),
                  channel('wool_boucle_Diffuse','256x256')),quality=88)
encode('cloth',*rgb(channel('cotton_jersey_Diffuse','256x256'),channel('poly_wool_herringbone_Diffuse','256x256'),
                    channel('poly_wool_herringbone_nor_gl','256x256','G')),quality=88)
for size in [512,1024]:
    encode('oak-'+str(size),'oak_veneer_02_Diffuse.jpg','-resize',str(size)+'x','-sigmoidal-contrast','6x70%','-modulate','94,85,100',quality=88)
    encode('oak-detail-'+str(size),*rgb(channel('oak_veneer_02_nor_gl',str(size)+'x'+str(size),'G'),
             channel('oak_veneer_02_arm',str(size)+'x'+str(size),'G'),channel('oak_veneer_02_arm',str(size)+'x'+str(size),'R')))
