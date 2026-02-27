#!/usr/bin/env python3
"""Print full glTF structure from a simple export"""

import tempfile
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from ionet_11 import (
    IOScene, IOModel, IOMesh, IOPolygon, IOVertex, IOBone,
    IOBoneWeight, IOSkeleton, IOPrimitive, Vector3, GLTFExporter
)

# Create simple scene
scene = IOScene()
scene.name = 'Test'

model = IOModel()
scene.models.append(model)

skeleton = IOSkeleton()
bone = IOBone()
bone.name = 'Root'
bone.translation = Vector3(0, 0, 0)
bone.rotation_euler = Vector3(0, 0, 0)
bone.scale = Vector3(1, 1, 1)
skeleton.root_bones.append(bone)
model.skeleton = skeleton

mesh = IOMesh()
mesh.name = 'Mesh'
for i in range(3):
    v = IOVertex()
    v.position = Vector3(float(i), 0, 0)
    v.normal = Vector3(0, 1, 0)
    w = IOBoneWeight()
    w.bone_name = 'Root'
    w.weight = 1.0
    v.envelope.weights.append(w)
    mesh.vertices.append(v)

poly = IOPolygon()
poly.primitive_type = IOPrimitive.TRIANGLE
poly.indicies = [0, 1, 2]
mesh.polygons.append(poly)
model.meshes.append(mesh)

# Export
with tempfile.NamedTemporaryFile(suffix='.glb', delete=False) as f:
    path = f.name

GLTFExporter.export_scene_static(scene, path, format_type='GLB')

# Parse and print
with open(path, 'rb') as f:
    data = f.read()

json_len = struct.unpack('<I', data[12:16])[0]
gltf = json.loads(data[20:20+json_len].decode())

print('=== GLTF STRUCTURE ===')
print(json.dumps(gltf, indent=2))

import os
os.unlink(path)
