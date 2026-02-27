#!/usr/bin/env python3
"""Test winding order and UV flip fixes"""

from hsd_raw import HSDRawFile, HSDJOBJ
from model_exporter_11 import ModelExporter, ModelExportSettings, JointMap
from ionet_11 import IOScene, IOManager, ExportSettings, GLTFExporter

# Load Fox costume .dat directly (this has _joint roots)
print("Loading PlFxNr.dat...")
hsd_file = HSDRawFile(file_path='/Users/joeviscardi/source/repos/melee-blender/iso-export/exported/PlFxNr.dat')
print('Roots:', [r.name for r in hsd_file.roots])

# Find JOBJ root
root_jobj = None
for r in hsd_file.roots:
    if r.data and r.data._s:
        try:
            jobj = HSDJOBJ(r.data._s)
            if jobj.child is not None:
                root_jobj = jobj
                break
        except:
            pass

if root_jobj:
    print('Found JOBJ root')
    settings = ModelExportSettings()
    settings.directory = '/tmp/fox_test'
    exporter = ModelExporter(root_jobj, settings, JointMap())
    scene = exporter.scene
    
    if scene.models and scene.models[0].meshes:
        model = scene.models[0]
        m = model.meshes[0]
        print(f'Model meshes: {len(model.meshes)}, vertices: {len(m.vertices)}')
        
        # Check winding order before export
        if m.polygons:
            p = m.polygons[0]
            print(f'Pre-export polygon indices (first 9): {p.indicies[:9]}')
        
        # Export via IOManager which should flip winding order
        export_settings = ExportSettings()
        print(f'Export settings: flip_uvs={export_settings.flip_uvs}, flip_winding={export_settings.flip_winding_order}')
        
        IOManager.export_scene(scene, '/tmp/fox_winding_test.glb', export_settings)
        print('Exported to /tmp/fox_winding_test.glb')
        
        # Check indices after export
        if m.polygons:
            p = m.polygons[0]
            print(f'Post-export polygon indices (first 9): {p.indicies[:9]}')
else:
    print("No JOBJ root found!")
