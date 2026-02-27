#!/usr/bin/env python3
from hsd_raw import HSDRawFile, HSDJOBJ
from model_exporter_11 import ModelExporter, ModelExportSettings, JointMap
from ionet_11 import IOManager, ExportSettings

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
model = scene.models[0]

# Count envelopes before export transforms
mesh_count = len(model.meshes)
vert_count = sum(len(m.vertices) for m in model.meshes)
with_weights = 0
total_weights = 0
for m in model.meshes:
    for v in m.vertices:
        if v.envelope.weights:
            with_weights += 1
            total_weights += len(v.envelope.weights)

print(f"Meshes: {mesh_count}, Vertices: {vert_count}")
print(f"Vertices with weights: {with_weights}, total weights: {total_weights}")

# Apply export transforms
exp = ExportSettings()
IOManager.apply_export_transformations(scene, exp)

vert_count2 = sum(len(m.vertices) for m in model.meshes)
with_weights2 = 0
total_weights2 = 0
for m in model.meshes:
    for v in m.vertices:
        if v.envelope.weights:
            with_weights2 += 1
            total_weights2 += len(v.envelope.weights)

print(f"After transforms - Vertices: {vert_count2}, vertices with weights: {with_weights2}, total weights: {total_weights2}")

# Check has_envelopes per mesh
meshes_with_env = sum(1 for m in model.meshes if m.has_envelopes())
print(f"Meshes with envelopes: {meshes_with_env}")
