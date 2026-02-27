#!/usr/bin/env python3
"""Test export transformations"""

from hsd_raw import HSDRawFile, HSDJOBJ
from model_exporter_11 import ModelExporter, ModelExportSettings, JointMap
from ionet_11 import IOScene, IOManager, ExportSettings

# Load Fox
hsd_file = HSDRawFile(file_path='/Users/joeviscardi/source/repos/melee-blender/iso-export/exported/PlFxNr.dat')
root_jobj = None
for r in hsd_file.roots:
    if r.data and r.data._s and r.name.endswith('_joint'):
        root_jobj = HSDJOBJ(r.data._s)
        break

settings = ModelExportSettings()
settings.directory = '/tmp'
exporter = ModelExporter(root_jobj, settings, JointMap())
scene = exporter.scene

print('BEFORE apply_export_transformations:')
if scene.models:
    model = scene.models[0]
    if model.meshes:
        m = model.meshes[0]
        if m.vertices:
            v = m.vertices[0]
            print(f'  Vertex 0 pos: {v.position.x:.4f}, {v.position.y:.4f}, {v.position.z:.4f}')
            print(f'  Vertex 0 use_bind_matrix: {v.envelope.use_bind_matrix}')
        if m.polygons:
            p = m.polygons[0]
            print(f'  Polygon 0 indices[:9]: {p.indicies[:9]}')

# Apply transformations
export_settings = ExportSettings()
print(f'\nApplying transformations: flip_uvs={export_settings.flip_uvs}, flip_winding={export_settings.flip_winding_order}')
IOManager.apply_export_transformations(scene, export_settings)

print('\nAFTER apply_export_transformations:')
if scene.models:
    model = scene.models[0]
    if model.meshes:
        m = model.meshes[0]
        if m.vertices:
            v = m.vertices[0]
            print(f'  Vertex 0 pos: {v.position.x:.4f}, {v.position.y:.4f}, {v.position.z:.4f}')
        if m.polygons:
            p = m.polygons[0]
            print(f'  Polygon 0 indices[:9]: {p.indicies[:9]}')
