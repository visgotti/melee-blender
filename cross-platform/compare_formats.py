#!/usr/bin/env python3
"""
Compare SMD, DAE, and GLB exports to find discrepancies.
"""

import os
import sys
import struct
import json
import re
from pathlib import Path
from collections import defaultdict
import xml.etree.ElementTree as ET

def parse_smd(filepath):
    """Parse SMD file and extract vertex/bone data."""
    result = {
        'bones': [],
        'triangles': [],
        'vertices': [],
        'bone_weights': defaultdict(list),
        'stats': {}
    }
    
    if not os.path.exists(filepath):
        print(f"  SMD file not found: {filepath}")
        return result
    
    with open(filepath, 'r') as f:
        lines = f.readlines()
    
    section = None
    triangle_data = []
    current_material = None
    
    for line in lines:
        line = line.strip()
        
        if line == 'nodes':
            section = 'nodes'
            continue
        elif line == 'skeleton':
            section = 'skeleton'
            continue
        elif line == 'triangles':
            section = 'triangles'
            continue
        elif line == 'end':
            section = None
            continue
        
        if section == 'nodes' and line:
            # Format: bone_id "bone_name" parent_id
            match = re.match(r'(\d+)\s+"([^"]+)"\s+(-?\d+)', line)
            if match:
                bone_id, bone_name, parent_id = match.groups()
                result['bones'].append({
                    'id': int(bone_id),
                    'name': bone_name,
                    'parent': int(parent_id)
                })
        
        elif section == 'triangles' and line:
            if not line.startswith(' ') and not line[0].isdigit():
                # Material name
                current_material = line
            else:
                # Vertex line: bone_id pos_x pos_y pos_z norm_x norm_y norm_z u v [weights]
                parts = line.split()
                if len(parts) >= 9:
                    try:
                        bone_id = int(parts[0])
                        pos = (float(parts[1]), float(parts[2]), float(parts[3]))
                        norm = (float(parts[4]), float(parts[5]), float(parts[6]))
                        uv = (float(parts[7]), float(parts[8]))
                        
                        # Parse bone weights if present
                        weights = []
                        if len(parts) > 9:
                            num_weights = int(parts[9])
                            for i in range(num_weights):
                                w_bone = int(parts[10 + i*2])
                                w_val = float(parts[11 + i*2])
                                weights.append((w_bone, w_val))
                        else:
                            weights = [(bone_id, 1.0)]
                        
                        result['vertices'].append({
                            'pos': pos,
                            'norm': norm,
                            'uv': uv,
                            'weights': weights,
                            'material': current_material
                        })
                    except (ValueError, IndexError) as e:
                        pass
    
    # Compute stats
    result['stats'] = {
        'bone_count': len(result['bones']),
        'vertex_count': len(result['vertices']),
        'triangle_count': len(result['vertices']) // 3
    }
    
    return result


def parse_dae(filepath):
    """Parse DAE (COLLADA) file and extract mesh data."""
    result = {
        'geometries': [],
        'bones': [],
        'vertices': [],
        'stats': {}
    }
    
    if not os.path.exists(filepath):
        print(f"  DAE file not found: {filepath}")
        return result
    
    try:
        tree = ET.parse(filepath)
        root = tree.getroot()
        
        # Handle namespaces
        ns = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
        
        # Count geometries
        geometries = root.findall('.//c:geometry', ns)
        result['stats']['geometry_count'] = len(geometries)
        
        # Count vertices in each geometry
        total_verts = 0
        for geom in geometries:
            mesh = geom.find('c:mesh', ns)
            if mesh:
                # Find position source
                sources = mesh.findall('c:source', ns)
                for source in sources:
                    float_array = source.find('c:float_array', ns)
                    if float_array is not None:
                        accessor = source.find('.//c:accessor', ns)
                        if accessor is not None:
                            stride = int(accessor.get('stride', '3'))
                            count = int(accessor.get('count', '0'))
                            if stride == 3:  # Position data
                                total_verts += count
                                # Parse actual vertex positions
                                if float_array.text:
                                    values = [float(x) for x in float_array.text.split()]
                                    for i in range(0, len(values), 3):
                                        if i + 2 < len(values):
                                            result['vertices'].append((values[i], values[i+1], values[i+2]))
                                break
        
        result['stats']['vertex_count'] = total_verts
        
        # Count joints
        joints = root.findall('.//c:node[@type="JOINT"]', ns)
        result['stats']['joint_count'] = len(joints)
        for joint in joints:
            result['bones'].append(joint.get('name', 'unnamed'))
        
    except ET.ParseError as e:
        print(f"  Error parsing DAE: {e}")
    
    return result


def parse_glb(filepath):
    """Parse GLB file and extract mesh data."""
    result = {
        'meshes': [],
        'nodes': [],
        'vertices': [],
        'stats': {}
    }
    
    if not os.path.exists(filepath):
        print(f"  GLB file not found: {filepath}")
        return result
    
    with open(filepath, 'rb') as f:
        # Read header
        magic = f.read(4)
        if magic != b'glTF':
            print(f"  Invalid GLB magic: {magic}")
            return result
        
        version = struct.unpack('<I', f.read(4))[0]
        length = struct.unpack('<I', f.read(4))[0]
        
        # Read JSON chunk
        chunk_length = struct.unpack('<I', f.read(4))[0]
        chunk_type = struct.unpack('<I', f.read(4))[0]
        
        if chunk_type != 0x4E4F534A:  # 'JSON'
            print(f"  Expected JSON chunk, got: {hex(chunk_type)}")
            return result
        
        json_data = f.read(chunk_length)
        gltf = json.loads(json_data.decode('utf-8'))
        
        # Read binary chunk
        if f.tell() < length:
            bin_chunk_length = struct.unpack('<I', f.read(4))[0]
            bin_chunk_type = struct.unpack('<I', f.read(4))[0]
            binary_data = f.read(bin_chunk_length)
        else:
            binary_data = b''
        
        # Parse meshes
        meshes = gltf.get('meshes', [])
        result['stats']['mesh_count'] = len(meshes)
        
        for i, mesh in enumerate(meshes):
            mesh_info = {
                'name': mesh.get('name', f'mesh_{i}'),
                'primitives': len(mesh.get('primitives', []))
            }
            result['meshes'].append(mesh_info)
        
        # Parse nodes
        nodes = gltf.get('nodes', [])
        result['stats']['node_count'] = len(nodes)
        
        joint_nodes = 0
        for node in nodes:
            result['nodes'].append(node.get('name', 'unnamed'))
            if 'skin' in gltf and 'joints' in gltf['skins'][0]:
                joint_nodes = len(gltf['skins'][0]['joints'])
        
        result['stats']['joint_count'] = joint_nodes
        
        # Extract vertex positions
        accessors = gltf.get('accessors', [])
        buffer_views = gltf.get('bufferViews', [])
        
        for mesh in meshes:
            for prim in mesh.get('primitives', []):
                pos_accessor_idx = prim.get('attributes', {}).get('POSITION')
                if pos_accessor_idx is not None and pos_accessor_idx < len(accessors):
                    accessor = accessors[pos_accessor_idx]
                    view_idx = accessor.get('bufferView')
                    if view_idx is not None and view_idx < len(buffer_views):
                        view = buffer_views[view_idx]
                        offset = view.get('byteOffset', 0) + accessor.get('byteOffset', 0)
                        count = accessor.get('count', 0)
                        
                        # Read positions
                        for j in range(min(count, 100)):  # Sample first 100
                            pos = offset + j * 12
                            if pos + 12 <= len(binary_data):
                                x, y, z = struct.unpack('<fff', binary_data[pos:pos+12])
                                result['vertices'].append((x, y, z))
        
        result['stats']['vertex_count'] = sum(
            accessors[prim.get('attributes', {}).get('POSITION', 0)].get('count', 0)
            for mesh in meshes
            for prim in mesh.get('primitives', [])
            if prim.get('attributes', {}).get('POSITION') is not None
        )
        
    return result


def analyze_vertex_positions(vertices, name):
    """Analyze vertex positions for anomalies."""
    if not vertices:
        print(f"  {name}: No vertices to analyze")
        return
    
    # Get positions (handle both tuple and dict formats)
    positions = []
    for v in vertices:
        if isinstance(v, dict):
            positions.append(v['pos'])
        else:
            positions.append(v)
    
    xs = [p[0] for p in positions]
    ys = [p[1] for p in positions]
    zs = [p[2] for p in positions]
    
    print(f"\n  {name} Vertex Analysis ({len(positions)} samples):")
    print(f"    X range: [{min(xs):.4f}, {max(xs):.4f}]")
    print(f"    Y range: [{min(ys):.4f}, {max(ys):.4f}]")
    print(f"    Z range: [{min(zs):.4f}, {max(zs):.4f}]")
    
    # Check for zeros
    zero_count = sum(1 for p in positions if p[0] == 0 and p[1] == 0 and p[2] == 0)
    if zero_count > 0:
        print(f"    ⚠️  Zero positions: {zero_count} ({zero_count*100/len(positions):.1f}%)")
    
    # Check for NaN/Inf
    import math
    nan_count = sum(1 for p in positions if any(math.isnan(x) or math.isinf(x) for x in p))
    if nan_count > 0:
        print(f"    ⚠️  NaN/Inf positions: {nan_count}")
    
    # Sample first 10 vertices
    print(f"    First 10 vertices:")
    for i, p in enumerate(positions[:10]):
        print(f"      [{i}] ({p[0]:.4f}, {p[1]:.4f}, {p[2]:.4f})")


def compare_formats():
    """Compare all three export formats."""
    base_dir = Path("/Users/joeviscardi/source/repos/melee-blender")
    
    smd_path = base_dir / "hsd-export/exported/Fox/models/Fox.smd"
    dae_path = base_dir / "hsd-export/exported/Fox/models/Fox.dae"
    glb_stage2_path = base_dir / "hsd-export/exported/Fox/models/Fox.glb"  # Stage 2 GLB
    glb_path = base_dir / "final-export/exported/Fox.glb"  # Stage 3 GLB (pure Python)
    
    print("=" * 60)
    print("FORMAT COMPARISON ANALYSIS")
    print("=" * 60)
    
    # Parse all formats
    print("\n📄 Parsing SMD...")
    smd_data = parse_smd(smd_path)
    print(f"  Bones: {smd_data['stats'].get('bone_count', 0)}")
    print(f"  Vertices: {smd_data['stats'].get('vertex_count', 0)}")
    print(f"  Triangles: {smd_data['stats'].get('triangle_count', 0)}")
    
    print("\n📄 Parsing DAE...")
    dae_data = parse_dae(dae_path)
    print(f"  Geometries: {dae_data['stats'].get('geometry_count', 0)}")
    print(f"  Vertices: {dae_data['stats'].get('vertex_count', 0)}")
    print(f"  Joints: {dae_data['stats'].get('joint_count', 0)}")
    
    print("\n📄 Parsing Stage 2 GLB (ionet export)...")
    glb_stage2_data = parse_glb(glb_stage2_path)
    print(f"  Meshes: {glb_stage2_data['stats'].get('mesh_count', 0)}")
    print(f"  Vertices: {glb_stage2_data['stats'].get('vertex_count', 0)}")
    print(f"  Nodes: {glb_stage2_data['stats'].get('node_count', 0)}")
    print(f"  Joints: {glb_stage2_data['stats'].get('joint_count', 0)}")
    
    print("\n📄 Parsing Stage 3 GLB (pure Python)...")
    glb_data = parse_glb(glb_path)
    print(f"  Meshes: {glb_data['stats'].get('mesh_count', 0)}")
    print(f"  Vertices: {glb_data['stats'].get('vertex_count', 0)}")
    print(f"  Nodes: {glb_data['stats'].get('node_count', 0)}")
    print(f"  Joints: {glb_data['stats'].get('joint_count', 0)}")
    
    # Analyze vertices
    print("\n" + "=" * 60)
    print("VERTEX POSITION ANALYSIS")
    print("=" * 60)
    
    analyze_vertex_positions(smd_data['vertices'][:100], "SMD")
    analyze_vertex_positions(dae_data['vertices'][:100], "DAE")
    analyze_vertex_positions(glb_stage2_data['vertices'][:100], "GLB Stage 2")
    analyze_vertex_positions(glb_data['vertices'][:100], "GLB Stage 3")
    
    # Compare bone names
    print("\n" + "=" * 60)
    print("BONE/JOINT COMPARISON")
    print("=" * 60)
    
    smd_bones = set(b['name'] for b in smd_data['bones'])
    dae_bones = set(dae_data['bones'])
    glb_nodes = set(glb_data['nodes'])
    
    print(f"\n  SMD bones: {len(smd_bones)}")
    print(f"  DAE joints: {len(dae_bones)}")
    print(f"  GLB Stage 2 nodes: {len(glb_stage2_data['nodes'])}")
    print(f"  GLB Stage 3 nodes: {len(glb_nodes)}")
    
    # First 10 bones from each
    print("\n  First 10 SMD bones:", list(smd_bones)[:10])
    print("  First 10 DAE joints:", dae_data['bones'][:10])
    print("  First 10 GLB Stage 2 nodes:", glb_stage2_data['nodes'][:10])
    print("  First 10 GLB Stage 3 nodes:", glb_data['nodes'][:10])
    
    # Check mesh names
    print("\n" + "=" * 60)
    print("MESH NAMES (GLB Stage 2)")
    print("=" * 60)
    for i, mesh in enumerate(glb_stage2_data['meshes'][:20]):
        print(f"  [{i}] {mesh['name']} - {mesh['primitives']} primitives")
    
    print("\n" + "=" * 60)
    print("MESH NAMES (GLB Stage 3)")
    print("=" * 60)
    for i, mesh in enumerate(glb_data['meshes'][:20]):
        print(f"  [{i}] {mesh['name']} - {mesh['primitives']} primitives")


if __name__ == '__main__':
    compare_formats()
