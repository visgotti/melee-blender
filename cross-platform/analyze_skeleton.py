#!/usr/bin/env python3
"""Analyze GLB skeleton/skin structure."""

import json
import struct
from pathlib import Path

glb_path = Path('/Users/joeviscardi/source/repos/melee-blender/final-export/exported/Fox.glb')
with open(glb_path, 'rb') as f:
    magic = f.read(4)
    version = struct.unpack('<I', f.read(4))[0]
    length = struct.unpack('<I', f.read(4))[0]
    chunk_len = struct.unpack('<I', f.read(4))[0]
    chunk_type = f.read(4)
    json_data = json.loads(f.read(chunk_len).decode('utf-8'))

# Print skeleton/skin info
print('=== SKELETON/SKIN INFO ===')
print(f"Skins: {len(json_data.get('skins', []))}")
for i, skin in enumerate(json_data.get('skins', [])):
    print(f"  Skin {i}: {len(skin.get('joints', []))} joints")
    print(f"    Skeleton: {skin.get('skeleton')}")
    inv_bind = skin.get('inverseBindMatrices')
    if inv_bind is not None:
        acc = json_data['accessors'][inv_bind]
        print(f"    InverseBindMatrices accessor: count={acc.get('count')}, type={acc.get('type')}")

# Check if meshes have skinning
print()
print('=== MESH SKINNING (first 10) ===')
for i, mesh in enumerate(json_data.get('meshes', [])[:10]):
    prim = mesh.get('primitives', [{}])[0]
    attrs = prim.get('attributes', {})
    has_joints = 'JOINTS_0' in attrs
    has_weights = 'WEIGHTS_0' in attrs
    print(f"  Mesh {i} ({mesh.get('name', 'unnamed')}): JOINTS_0={has_joints}, WEIGHTS_0={has_weights}")

# Check node hierarchy
print()
print('=== NODE HIERARCHY (first 15) ===')
for i, node in enumerate(json_data.get('nodes', [])[:15]):
    children = node.get('children', [])
    mesh_idx = node.get('mesh')
    skin_idx = node.get('skin')
    print(f"  Node {i} ({node.get('name', 'unnamed')}): children={children}, mesh={mesh_idx}, skin={skin_idx}")

# Compare Stage 2 GLB
print()
print('=' * 60)
print('=== STAGE 2 GLB (ionet) ===')
print('=' * 60)

glb2_path = Path('/Users/joeviscardi/source/repos/melee-blender/hsd-export/exported/Fox/models/Fox.glb')
with open(glb2_path, 'rb') as f:
    magic = f.read(4)
    version = struct.unpack('<I', f.read(4))[0]
    length = struct.unpack('<I', f.read(4))[0]
    chunk_len = struct.unpack('<I', f.read(4))[0]
    chunk_type = f.read(4)
    json_data2 = json.loads(f.read(chunk_len).decode('utf-8'))

print(f"Skins: {len(json_data2.get('skins', []))}")
for i, skin in enumerate(json_data2.get('skins', [])):
    print(f"  Skin {i}: {len(skin.get('joints', []))} joints")
    print(f"    Skeleton: {skin.get('skeleton')}")

print()
print('=== MESH SKINNING (first 10) ===')
for i, mesh in enumerate(json_data2.get('meshes', [])[:10]):
    prim = mesh.get('primitives', [{}])[0]
    attrs = prim.get('attributes', {})
    has_joints = 'JOINTS_0' in attrs
    has_weights = 'WEIGHTS_0' in attrs
    print(f"  Mesh {i} ({mesh.get('name', 'unnamed')}): JOINTS_0={has_joints}, WEIGHTS_0={has_weights}")

# Check joint indices in actual data
print()
print('=== CHECKING JOINT INDEX DATA ===')
# Read binary data
with open(glb_path, 'rb') as f:
    f.seek(12 + 8 + chunk_len)  # Skip header and json chunk
    bin_len = struct.unpack('<I', f.read(4))[0]
    bin_type = f.read(4)
    binary_data = f.read(bin_len)

# Find a mesh with joints and check the joint indices
for i, mesh in enumerate(json_data.get('meshes', [])[:5]):
    prim = mesh.get('primitives', [{}])[0]
    attrs = prim.get('attributes', {})
    joints_idx = attrs.get('JOINTS_0')
    if joints_idx is not None:
        acc = json_data['accessors'][joints_idx]
        view = json_data['bufferViews'][acc['bufferView']]
        offset = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
        count = acc['count']
        comp_type = acc.get('componentType', 5121)  # default UNSIGNED_BYTE
        
        print(f"  Mesh {i}: {count} joint indices at offset {offset}")
        # Sample first 10 joint indices
        sample = []
        for j in range(min(10, count)):
            if comp_type == 5121:  # UNSIGNED_BYTE
                idx = offset + j * 4  # VEC4
                if idx + 4 <= len(binary_data):
                    j0, j1, j2, j3 = struct.unpack('BBBB', binary_data[idx:idx+4])
                    sample.append((j0, j1, j2, j3))
            elif comp_type == 5123:  # UNSIGNED_SHORT
                idx = offset + j * 8
                if idx + 8 <= len(binary_data):
                    j0, j1, j2, j3 = struct.unpack('<HHHH', binary_data[idx:idx+8])
                    sample.append((j0, j1, j2, j3))
        print(f"    First 10 joint indices: {sample}")
        break
