"""Check the eight offline masters without importing them all into GPU memory."""
import argparse
import json
from pathlib import Path

import numpy as np


def verify(path, triangles):
    data = np.memmap(path, dtype='uint8', mode='r')
    assert bytes(data[:4]) == b'glTF' and int.from_bytes(data[8:12], 'little') == len(data)
    size = int.from_bytes(data[12:16], 'little')
    doc = json.loads(data[20:20 + size].tobytes())
    assert 28 + size + doc['buffers'][0]['byteLength'] == len(data)

    def accessor(index):
        spec = doc['accessors'][index]
        view = doc['bufferViews'][spec['bufferView']]
        dtype = {5126: '<f4', 5125: '<u4', 5121: 'u1', 5123: '<u2'}[spec['componentType']]
        width = dict(VEC2=2, VEC3=3, VEC4=4, SCALAR=1, MAT4=16)[spec['type']]
        offset = 28 + size + view.get('byteOffset', 0) + spec.get('byteOffset', 0)
        return np.ndarray((spec['count'], width), dtype=dtype, buffer=data, offset=offset)

    primitive = doc['meshes'][0]['primitives'][0]
    attrs = {k: accessor(i) for k, i in primitive['attributes'].items()}
    indices = accessor(primitive['indices']).reshape(-1, 3)
    assert primitive.get('mode', 4) == 4 and len(indices) == triangles
    count = len(attrs['POSITION'])
    assert indices.max() < count
    assert all(len(x) == count and np.isfinite(x).all() for x in attrs.values())
    skin = doc['skins'][0]
    assert len(skin['joints']) == 52 and attrs['JOINTS_0'].max() < 52
    assert accessor(skin['inverseBindMatrices']).shape == (52, 16)
    assert np.allclose(attrs['WEIGHTS_0'].sum(1), 1, atol=.0001)
    assert attrs['WEIGHTS_0'].min() >= 0
    print(path, count, 'vertices', triangles, 'triangles OK', flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Do not disable validation with python -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=Path('artifacts/masters'))
    root = parser.parse_args().root
    for prefix, triangles in [('', 12_200_000), ('mobile', 3_500_000)]:
        for role in ('student-f', 'student-m', 'teacher-f', 'teacher-m'):
            verify(root / prefix / (role + '-100x.glb'), triangles)
