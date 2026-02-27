#!/usr/bin/env python3
"""Debug GLB structure"""
import json
import struct
import sys

def inspect_glb(path):
    with open(path, 'rb') as f:
        data = f.read()
    
    # Parse GLB header
    magic = struct.unpack('<I', data[0:4])[0]
    version = struct.unpack('<I', data[4:8])[0]
    length = struct.unpack('<I', data[8:12])[0]
    
    print(f"GLB: magic={hex(magic)} version={version} length={length}")
    
    # Parse JSON chunk
    json_len = struct.unpack('<I', data[12:16])[0]
    json_type = struct.unpack('<I', data[16:20])[0]
    json_text = data[20:20+json_len].decode('utf-8')
    
    gltf = json.loads(json_text)
    
    print(f"\n=== NODES ({len(gltf.get('nodes', []))}) ===")
    for i, n in enumerate(gltf.get('nodes', [])[:20]):
        t = n.get('translation', [0,0,0])
        r = n.get('rotation', [0,0,0,1])
        mesh_str = f" mesh={n['mesh']}" if 'mesh' in n else ""
        skin_str = f" skin={n['skin']}" if 'skin' in n else ""
        children_str = f" children={n['children']}" if 'children' in n else ""
        print(f"  {i}: {n.get('name','')} T=[{t[0]:.2f},{t[1]:.2f},{t[2]:.2f}]{mesh_str}{skin_str}{children_str}")
    if len(gltf.get('nodes', [])) > 20:
        print(f"  ... and {len(gltf['nodes']) - 20} more")
    
    print(f"\n=== SKINS ({len(gltf.get('skins', []))}) ===")
    for i, s in enumerate(gltf.get('skins', [])):
        print(f"  {i}: joints={len(s.get('joints', []))} skeleton={s.get('skeleton')}")
    
    print(f"\n=== MESHES ({len(gltf.get('meshes', []))}) ===")
    for i, m in enumerate(gltf.get('meshes', [])[:10]):
        prims = m.get('primitives', [])
        has_joints = any('JOINTS_0' in p.get('attributes', {}) for p in prims)
        print(f"  {i}: {m.get('name','')} primitives={len(prims)} hasJOINTS={has_joints}")
    if len(gltf.get('meshes', [])) > 10:
        print(f"  ... and {len(gltf['meshes']) - 10} more")
    
    print(f"\n=== MATERIALS ({len(gltf.get('materials', []))}) ===")
    for i, m in enumerate(gltf.get('materials', [])[:5]):
        has_tex = 'baseColorTexture' in m.get('pbrMetallicRoughness', {})
        print(f"  {i}: {m.get('name','')} hasTexture={has_tex}")
    if len(gltf.get('materials', [])) > 5:
        print(f"  ... and {len(gltf['materials']) - 5} more")
    
    print(f"\n=== TEXTURES/IMAGES ===")
    print(f"  textures: {len(gltf.get('textures', []))}")
    print(f"  images: {len(gltf.get('images', []))}")
    print(f"  samplers: {len(gltf.get('samplers', []))}")
    
    # Check scene structure
    print(f"\n=== SCENE ===")
    scenes = gltf.get('scenes', [])
    if scenes:
        scene = scenes[0]
        print(f"  root nodes: {scene.get('nodes', [])}")

if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else '/Users/joeviscardi/source/repos/melee-blender/final-export/exported/Bowser.glb'
    inspect_glb(path)
