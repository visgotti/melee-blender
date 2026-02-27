#!/usr/bin/env python3
from hsd_raw import HSDRawFile, HSDJOBJ
from model_exporter_11 import ModelExporter, ModelExportSettings, JointMap

hsd_file = HSDRawFile(file_path='/Users/joeviscardi/source/repos/melee-blender/iso-export/exported/PlFxNr.dat')
root_jobj = None
for r in hsd_file.roots:
    if r.data and r.data._s and r.name.endswith('_joint'):
        root_jobj = HSDJOBJ(r.data._s)
        break

exp = ModelExporter(root_jobj, ModelExportSettings(), JointMap())
model = exp.scene.models[0]

sums = []
for m in model.meshes:
    for v in m.vertices:
        if v.envelope.weights:
            s = sum(w.weight for w in v.envelope.weights)
            sums.append(s)

if sums:
    print('weights:', len(sums))
    print('min', min(sums), 'max', max(sums))
    avg = sum(sums)/len(sums)
    print('avg', avg)
    off = sum(1 for s in sums if abs(s-1.0) > 0.01)
    print('off_by>0.01', off)
