#!/usr/bin/env python3
import json, struct
from pathlib import Path

path = Path('/tmp/fox_check/Fox.glb')
if not path.exists():
    print('GLB not found', path)
    raise SystemExit(1)

with path.open('rb') as f:
    header = f.read(12)
    magic, version, length = struct.unpack('<4sII', header)
    if magic != b'glTF':
        print('Not GLB')
        raise SystemExit(1)
    # JSON chunk
    chunk_header = f.read(8)
    chunk_len, chunk_type = struct.unpack('<II', chunk_header)
    json_bytes = f.read(chunk_len)
    gltf = json.loads(json_bytes.decode('utf-8'))

print('skins', 'skins' in gltf, 'count', len(gltf.get('skins', [])))
if 'skins' in gltf:
    print('joints len', len(gltf['skins'][0].get('joints', [])))
print('nodes', len(gltf.get('nodes', [])))
print('meshes', len(gltf.get('meshes', [])))
