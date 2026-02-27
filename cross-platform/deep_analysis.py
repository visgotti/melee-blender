#!/usr/bin/env python3
"""
Deep analysis of vertex weights and joint bindings.
"""

import json
import struct
from pathlib import Path

def analyze_glb_weights(glb_path, name):
    """Analyze vertex weights and joint indices in GLB."""
    print(f"\n{'='*60}")
    print(f"ANALYZING: {name}")
    print(f"{'='*60}")
    
    with open(glb_path, 'rb') as f:
        magic = f.read(4)
        version = struct.unpack('<I', f.read(4))[0]
        length = struct.unpack('<I', f.read(4))[0]
        chunk_len = struct.unpack('<I', f.read(4))[0]
        chunk_type = f.read(4)
        json_data = json.loads(f.read(chunk_len).decode('utf-8'))
        
        # Read binary chunk
        f.seek(12 + 8 + chunk_len)
        bin_len = struct.unpack('<I', f.read(4))[0]
        bin_type = f.read(4)
        binary_data = f.read(bin_len)
    
    accessors = json_data.get('accessors', [])
    buffer_views = json_data.get('bufferViews', [])
    
    # Analyze each mesh
    for mesh_idx, mesh in enumerate(json_data.get('meshes', [])[:5]):
        prim = mesh.get('primitives', [{}])[0]
        attrs = prim.get('attributes', {})
        
        pos_idx = attrs.get('POSITION')
        joints_idx = attrs.get('JOINTS_0')
        weights_idx = attrs.get('WEIGHTS_0')
        
        if pos_idx is None:
            continue
        
        pos_acc = accessors[pos_idx]
        count = pos_acc['count']
        
        print(f"\n  Mesh {mesh_idx} ({mesh.get('name', 'unnamed')}): {count} vertices")
        
        # Get position data
        pos_view = buffer_views[pos_acc['bufferView']]
        pos_offset = pos_view.get('byteOffset', 0) + pos_acc.get('byteOffset', 0)
        
        # Sample first 5 positions
        print(f"    First 5 positions:")
        for i in range(min(5, count)):
            p = pos_offset + i * 12
            x, y, z = struct.unpack('<fff', binary_data[p:p+12])
            print(f"      [{i}] ({x:.4f}, {y:.4f}, {z:.4f})")
        
        if joints_idx is not None and weights_idx is not None:
            joints_acc = accessors[joints_idx]
            weights_acc = accessors[weights_idx]
            
            joints_view = buffer_views[joints_acc['bufferView']]
            weights_view = buffer_views[weights_acc['bufferView']]
            
            joints_offset = joints_view.get('byteOffset', 0) + joints_acc.get('byteOffset', 0)
            weights_offset = weights_view.get('byteOffset', 0) + weights_acc.get('byteOffset', 0)
            
            # Check component types
            joints_comp = joints_acc.get('componentType', 5121)
            weights_comp = weights_acc.get('componentType', 5126)
            
            print(f"    First 5 joint/weight pairs:")
            for i in range(min(5, count)):
                # Read joint indices
                if joints_comp == 5121:  # UNSIGNED_BYTE
                    j = joints_offset + i * 4
                    j0, j1, j2, j3 = struct.unpack('BBBB', binary_data[j:j+4])
                elif joints_comp == 5123:  # UNSIGNED_SHORT
                    j = joints_offset + i * 8
                    j0, j1, j2, j3 = struct.unpack('<HHHH', binary_data[j:j+8])
                else:
                    j0, j1, j2, j3 = 0, 0, 0, 0
                
                # Read weights
                if weights_comp == 5126:  # FLOAT
                    w = weights_offset + i * 16
                    w0, w1, w2, w3 = struct.unpack('<ffff', binary_data[w:w+16])
                else:
                    w0, w1, w2, w3 = 0, 0, 0, 0
                
                print(f"      [{i}] joints=({j0},{j1},{j2},{j3}) weights=({w0:.3f},{w1:.3f},{w2:.3f},{w3:.3f})")
            
            # Check for out-of-range joint indices
            max_joint = 0
            out_of_range = 0
            total_verts = joints_acc['count']
            for i in range(total_verts):
                if joints_comp == 5121:
                    j = joints_offset + i * 4
                    if j + 4 <= len(binary_data):
                        j0, j1, j2, j3 = struct.unpack('BBBB', binary_data[j:j+4])
                        max_joint = max(max_joint, j0, j1, j2, j3)
                        
                        # Check weights
                        w = weights_offset + i * 16
                        if w + 16 <= len(binary_data):
                            w0, w1, w2, w3 = struct.unpack('<ffff', binary_data[w:w+16])
                            # If weight > 0, joint must be valid
                            if w0 > 0 and j0 >= 73: out_of_range += 1
                            if w1 > 0 and j1 >= 73: out_of_range += 1
                            if w2 > 0 and j2 >= 73: out_of_range += 1
                            if w3 > 0 and j3 >= 73: out_of_range += 1
            
            print(f"    Max joint index used: {max_joint}")
            if out_of_range > 0:
                print(f"    ⚠️ OUT OF RANGE JOINTS (>= 73): {out_of_range}")
    
    # Check nodes for transforms
    print(f"\n  Joint transforms (first 10):")
    for i, node in enumerate(json_data.get('nodes', [])[:10]):
        translation = node.get('translation', [0, 0, 0])
        rotation = node.get('rotation', [0, 0, 0, 1])
        scale = node.get('scale', [1, 1, 1])
        print(f"    {node.get('name', 'unnamed')}: T={translation[:3]}, R={rotation[:4]}, S={scale[:3]}")

# Compare both GLB files
base = Path('/Users/joeviscardi/source/repos/melee-blender')
analyze_glb_weights(base / 'hsd-export/exported/Fox/models/Fox.glb', 'Stage 2 GLB (ionet)')
analyze_glb_weights(base / 'final-export/exported/Fox.glb', 'Stage 3 GLB (pure Python)')
