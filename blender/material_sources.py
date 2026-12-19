"""Download only the CC0 maps used in the consulting office."""
from pathlib import Path
import hashlib, json, requests, concurrent.futures
folder=Path(__file__).resolve().parents[1]/'artifacts/materials'
folder.mkdir(parents=True,exist_ok=True)
assets={'oak_veneer_02':['Diffuse','arm','nor_gl'],'wool_boucle':['Diffuse','arm','nor_gl'],
        'walnut_veneer_02':['Diffuse'],'rough_linen':['Diffuse'],'poly_wool_herringbone':['Diffuse','nor_gl'],
        'plastered_wall':['Diffuse'],'floor_tiles_02':['Diffuse'],'cotton_jersey':['Diffuse','nor_gl']}
def get(key):
    headers={'User-Agent':'ZhiwuOffice/1.0'}
    meta=requests.get('https://api.polyhaven.com/files/'+key,headers=headers,timeout=30).json()
    for name in assets[key]:
        info=meta[name]['1k']['jpg']
        dst=folder/(key+'_'+name+'.jpg')
        if not dst.exists() or hashlib.md5(dst.read_bytes()).hexdigest()!=info['md5']:
            r=requests.get(info['url'],headers=headers,timeout=45)
            r.raise_for_status()
            if hashlib.md5(r.content).hexdigest()!=info['md5']:raise ValueError(key)
            dst.write_bytes(r.content)
        print(dst.name, dst.stat().st_size,flush=True)
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(get,assets))
