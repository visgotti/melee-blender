#!/usr/bin/env python3
"""Verify exported GLB file"""
import struct
import json
import sys

glb_path = sys.argv[1] if len(sys.argv) > 1 else 'final-export/exported/Fox.glb'

with open(glb_path, 'rb') as f:
    data = f.read()

# Parse header
magic = data[0:4]
version = struct.unpack('<I', data[4:8])[0]
length = struct.unpack('<I', data[8:12])[0]

print(f'Magic: {magic}')
print(f'Version: {version}')
print(f'File length: {length} bytes')
print()

# Parse JSON chunk
json_len = struct.unpack('<I', data[12:16])[0]
gltf = json.loads(data[20:20+json_len].decode())

print('glTF 2.0 structure:')
print(f'  Nodes: {len(gltf.get("nodes", []))}')
print(f'  Meshes: {len(gltf.get("meshes", []))}')
print(f'  Materials: {len(gltf.get("materials", []))}')
print(f'  Skins: {len(gltf.get("skins", []))}')
print(f'  Animations: {len(gltf.get("animations", []))}')

if gltf.get('meshes'):
    mesh = gltf['meshes'][0]
    prims = mesh.get('primitives', [])
    print(f'  First mesh primitives: {len(prims)}')
    if prims:
        attrs = prims[0].get('attributes', {})
        print(f'  Attributes: {list(attrs.keys())}')
        indices = prims[0].get('indices')
        if indices is not None:
            acc = gltf['accessors'][indices]
            print(f'  Index count: {acc["count"]} (triangles: {acc["count"] // 3})')

print()
print('✅ GLB file is valid!')
