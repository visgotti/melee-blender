#!/usr/bin/env python3
"""Debug bone parent issue"""

import sys
sys.setrecursionlimit(100)  # Limit recursion to catch loop quickly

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

print(f"Found root jobj, tree_list has {len(root_jobj.tree_list)} joints")

settings = ModelExportSettings()
settings.directory = '/tmp'

print("Creating ModelExporter...")
try:
    exporter = ModelExporter(root_jobj, settings, JointMap())
    print("ModelExporter created successfully")
except RecursionError as e:
    print(f"RecursionError: {e}")
    import traceback
    traceback.print_exc()
