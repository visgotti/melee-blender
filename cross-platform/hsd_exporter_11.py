#!/usr/bin/env python3
"""
HSD Exporter - 1:1 Port from C# HSDLib

This module provides model and animation export using ONLY the 1:1 ported
HSDRawFile, HSDJOBJ, and related structures. No simplified implementations.

This is a direct port of:
- HSDCliExporter/Program.cs
- HSDRawViewer/Converters/ModelExporter.cs
- HSDCliAnimExporter/Program.cs + MayaAnimExporter.cs

Uses the full 1:1 IONET port from ionet_11.py
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
import numpy as np

# Support both module and standalone usage
try:
    from .hsd_raw import (
        HSDRawFile, HSDStruct, HSDAccessor, HSDJOBJ, HSDRootNode,
        HSDFigaTree, HSDTrack, JointTrackType, GXInterpolationType,
        FOBJKey, FOBJPlayer, FOBJFrameDecoder, JOBJ_FLAG
    )
    from .fighter_aj_manager import FighterAJManager
    try:
        from .maya_anim_exporter import MayaAnimExporter
    except Exception:  # Optional in browser builds
        MayaAnimExporter = None
    from .ionet_11 import (
        IOBone, IOSkeleton, IOModel, IOScene, IOMesh, IOVertex, 
        IOPolygon, IOEnvelope, IOBoneWeight, IOMaterial,
        SMDExporter, ColladaExporter, GLBExporter, IOManager,
        MathExt, ExportSettings, Vector3, GLTFExporter
    )
    from .model_exporter_11 import ModelExporter as FullModelExporter, ModelExportSettings as FullModelExportSettings
except ImportError:
    from hsd_raw import (
        HSDRawFile, HSDStruct, HSDAccessor, HSDJOBJ, HSDRootNode,
        HSDFigaTree, HSDTrack, JointTrackType, GXInterpolationType,
        FOBJKey, FOBJPlayer, FOBJFrameDecoder, JOBJ_FLAG
    )
    from fighter_aj_manager import FighterAJManager
    try:
        from maya_anim_exporter import MayaAnimExporter
    except Exception:  # Optional in browser builds
        MayaAnimExporter = None
    from ionet_11 import (
        IOBone, IOSkeleton, IOModel, IOScene, IOMesh, IOVertex, 
        IOPolygon, IOEnvelope, IOBoneWeight, IOMaterial,
        SMDExporter, ColladaExporter, GLBExporter, IOManager,
        MathExt, ExportSettings, Vector3, GLTFExporter
    )
    from model_exporter_11 import ModelExporter as FullModelExporter, ModelExportSettings as FullModelExportSettings


# ============================================================================
# JointMap - Port of HSDRawViewer/Tools/JointMap.cs
# ============================================================================

class JointMap:
    """
    Maps joint indices to names.
    Direct port of HSDRawViewer/Tools/JointMap.cs
    """
    
    def __init__(self):
        self._names: Dict[int, str] = {}
    
    def __getitem__(self, index: int) -> Optional[str]:
        return self._names.get(index)
    
    def __setitem__(self, index: int, name: str):
        self._names[index] = name
    
    def load_from_file(self, path: str):
        """Load joint names from file"""
        if not os.path.exists(path):
            return
        with open(path, 'r') as f:
            for i, line in enumerate(f):
                name = line.strip()
                if name:
                    self._names[i] = name


# ============================================================================
# ModelExportSettings - Port of ModelExporter.cs
# ============================================================================

@dataclass
class ModelExportSettings:
    """
    Settings for model export.
    Direct port of ModelExportSettings class.
    """
    directory: str = ""
    optimize: bool = True
    flip_uvs: bool = True
    export_bind_pose: bool = True
    export_mesh: bool = True
    export_textures: bool = True


# ============================================================================
# ModelExporter - 1:1 Port of HSDRawViewer/Converters/ModelExporter.cs
# ============================================================================

class ModelExporter:
    """
    Exports JOBJ to various model formats.
    Direct 1:1 port of HSDRawViewer/Converters/ModelExporter.cs
    Uses the full IONET 1:1 port from ionet_11.py
    """
    
    def __init__(self, jobj: HSDJOBJ, settings: ModelExportSettings, joint_map: JointMap):
        """
        Direct port of ModelExporter constructor.
        """
        self._root = jobj
        self._settings = settings
        self.scene = IOScene()
        self._model = IOModel()
        self._jobj_to_bone: Dict[int, IOBone] = {}  # Using bone count as key
        self._bone_count = 0
        
        self.scene.models.append(self._model)
        
        # Process joints - direct port of constructor logic
        # Pass identity matrix for initial transform
        identity = np.eye(4, dtype=np.float32)
        root_bone = self._process_joints(jobj, joint_map, identity)
        self._model.skeleton.root_bones.append(root_bone)
    
    def _process_joints(self, jobj: HSDJOBJ, joint_map: JointMap, transform: np.ndarray) -> IOBone:
        """
        Process JOBJ hierarchy into IOBone hierarchy.
        Direct 1:1 port of ProcessJoints method including transform parameter.
        Uses full IOBone class from ionet_11.py
        """
        # Create IOBone - exact port of C# logic
        name = joint_map[self._bone_count]
        if name is None:
            name = f"JOBJ_{self._bone_count}"
        
        # Create IOBone using full IONET class
        root = IOBone()
        root.name = name
        root.scale_x = jobj.SX
        root.scale_y = jobj.SY
        root.scale_z = jobj.SZ
        root.rotation_euler = Vector3(jobj.RX, jobj.RY, jobj.RZ)
        root.translation_x = jobj.TX
        root.translation_y = jobj.TY
        root.translation_z = jobj.TZ
        
        # Map jobj to bone
        self._jobj_to_bone[self._bone_count] = root
        self._bone_count += 1
        
        # Check if name is stored in jobj itself
        if jobj.class_name and joint_map[self._bone_count - 1] is None:
            root.name = jobj.class_name
        
        # Bind pose - exact port of C# logic
        if jobj.inverse_world_transform is not None and self._settings.export_bind_pose:
            mat = jobj.inverse_world_transform
            # Convert HSD_Matrix4x3 to 4x4 numpy array (exact port of C# layout)
            hsd_mat = np.array([
                [mat.M11, mat.M21, mat.M31, 0.0],
                [mat.M12, mat.M22, mat.M32, 0.0],
                [mat.M13, mat.M23, mat.M33, 0.0],
                [mat.M14, mat.M24, mat.M34, 1.0]
            ], dtype=np.float32)
            
            try:
                inv = np.linalg.inv(hsd_mat)
                parinv = np.linalg.inv(transform)
                # root.LocalTransform = inv * parinv
                # Store as numpy array for consistency
                root._local_transform_np = inv @ parinv
            except:
                pass
        
        # Update transform: transform = root.LocalTransform * transform
        # Use the numpy local transform if we computed one
        if hasattr(root, '_local_transform_np') and root._local_transform_np is not None:
            transform = root._local_transform_np @ transform
        else:
            # Convert Matrix4x4 to numpy array for multiplication
            local_mat = root.local_transform
            if local_mat is not None:
                # Matrix4x4 has m11-m44 properties (lowercase), convert to numpy
                local_np = np.array([
                    [local_mat.m11, local_mat.m12, local_mat.m13, local_mat.m14],
                    [local_mat.m21, local_mat.m22, local_mat.m23, local_mat.m24],
                    [local_mat.m31, local_mat.m32, local_mat.m33, local_mat.m34],
                    [local_mat.m41, local_mat.m42, local_mat.m43, local_mat.m44]
                ], dtype=np.float32)
                transform = local_np @ transform
        
        # Process children - exact port using Children property
        for c in jobj.children:
            child_bone = self._process_joints(c, joint_map, transform)
            root.add_child(child_bone)
        
        return root
    
    @staticmethod
    def export_file(file_path: str, root_jobj: HSDJOBJ, 
                    settings: ModelExportSettings = None, 
                    joint_map: JointMap = None):
        """
        Export JOBJ to file.
        Direct port of ExportFile static method.
        Uses IONET's IOManager for format detection and export.
        """
        if settings is None:
            settings = ModelExportSettings()
        if joint_map is None:
            joint_map = JointMap()
        
        settings.directory = os.path.dirname(file_path) + os.sep
        
        exporter = ModelExporter(root_jobj, settings, joint_map)
        
        # Use IONET's IOManager for export (1:1 port)
        IOManager.export_scene(exporter.scene, file_path)


# ============================================================================
# HSDExporter - Main interface (1:1 port)
# ============================================================================

class HSDExporter:
    """
    Main interface for exporting HSD files.
    Uses ONLY 1:1 ported modules - HSDRawFile, HSDJOBJ, etc.
    """
    
    def __init__(self):
        pass
    
    @staticmethod
    def _identify_as_jobj(name: str) -> bool:
        """
        Check if symbol name indicates a JOBJ type.
        Direct port of HSDRawFile.cs symbol_identificators logic.
        """
        if name is None:
            return False
        # Exact port of C# logic: x.EndsWith("_joint")
        if name.endswith("_joint"):
            return True
        return False
    
    def export_model(self, dat_path: str, character_name: str, output_dir: str) -> bool:
        """
        Export a character model from a .dat file.
        Uses 1:1 ported HSDRawFile for parsing.
        
        Direct port of HSDCliExporter/Program.cs Main method.
        """
        print(f"Exporting model from: {dat_path}")
        
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Load and parse HSD file using 1:1 ported HSDRawFile
        try:
            hsd_file = HSDRawFile(file_path=dat_path)
        except Exception as e:
            print(f"Error loading file: {e}")
            return False
        
        # Print available roots (same as C# debug output)
        print("Available roots in the file:")
        for r in hsd_file.roots:
            print(f"  - {r.name}")
        
        # Find the best JOBJ root - prefer one with the most geometry
        root_jobj = None
        root_name = None
        best_geom = -1
        best_joints = -1
        for r in hsd_file.roots:
            if r.data and r.data._s and isinstance(r.data, HSDJOBJ):
                jobj = r.data
                joint_count = len(jobj.tree_list)
                geom_count = 0
                for j in jobj.tree_list:
                    dobj = j.dobj
                    while dobj is not None:
                        pobj = dobj.pobj
                        while pobj is not None:
                            geom_count += 1
                            pobj = pobj.next
                        dobj = dobj.next
                if geom_count > best_geom or (geom_count == best_geom and joint_count > best_joints):
                    best_geom = geom_count
                    best_joints = joint_count
                    root_jobj = jobj
                    root_name = r.name
        
        # Fallback: try name pattern and then any root as JOBJ
        if root_jobj is None:
            for r in hsd_file.roots:
                if r.data and r.data._s:
                    if self._identify_as_jobj(r.name):
                        try:
                            jobj = HSDJOBJ(r.data._s)
                            root_jobj = jobj
                            root_name = r.name
                            break
                        except:
                            pass
        if root_jobj is None:
            for r in hsd_file.roots:
                if r.data and r.data._s:
                    try:
                        jobj = HSDJOBJ(r.data._s)
                        if len(jobj.tree_list) > 0:
                            root_jobj = jobj
                            root_name = r.name
                            break
                    except:
                        pass
        
        if root_jobj is None:
            print("No JOBJ root found in the file. Cannot export model.")
            return False
        
        print(f"Using root: {root_name}")

        # Get tree list (same as C# TreeList property)
        joint_count = len(root_jobj.tree_list)
        print(f"Found {joint_count} joints")
        
        # Create joint map (empty for now, could load from file)
        joint_map = JointMap()
        
        # Use full ModelExporter from model_exporter_11.py for mesh support
        full_settings = FullModelExportSettings()
        full_settings.directory = str(output_dir)
        full_settings.export_textures = True  # Export textures for GLB embedding
        
        print(f"Processing model with full mesh support...")
        exporter = FullModelExporter(root_jobj, full_settings, joint_map)
        scene = exporter.scene
        
        # Report what we found
        if scene.models:
            model = scene.models[0]
            total_verts = sum(len(m.vertices) for m in model.meshes)
            print(f"  Meshes: {len(model.meshes)}, Vertices: {total_verts}")
        
        # Apply transformations once before exporting to all formats
        from ionet_11 import ExportSettings
        settings = ExportSettings()  # Uses defaults: flip_uvs=True, flip_winding_order=True
        
        # Apply UV flip and winding order flip ONCE to the scene
        IOManager.apply_export_transformations(scene, settings)
        
        # Now export to each format with transformations disabled (already applied)
        no_transform_settings = ExportSettings(
            flip_uvs=False,
            flip_winding_order=False,
            smooth_normals=settings.smooth_normals,
            optimize=settings.optimize,
        )
        
        # Export to SMD
        smd_path = output_dir / f"{character_name}.smd"
        print(f"Exporting to {smd_path}...")
        SMDExporter.export_scene(scene, str(smd_path), no_transform_settings)
        print(f"✓ Exported SMD: {smd_path}")
        
        # Export to DAE
        dae_path = output_dir / f"{character_name}.dae"
        print(f"Exporting to {dae_path}...")
        ColladaExporter.export_scene(scene, str(dae_path), no_transform_settings)
        print(f"✓ Exported DAE: {dae_path}")
        
        # Also export directly to GLB for pure Python mode
        glb_path = output_dir / f"{character_name}.glb"
        print(f"Exporting to {glb_path}...")
        GLTFExporter.export_scene_static(scene, str(glb_path), no_transform_settings)
        print(f"✓ Exported GLB: {glb_path}")
        
        return True
    
    def export_animations(self, base_path: str, aj_path: str, output_dir: str) -> bool:
        """
        Export animations from fighter .dat files.
        Uses 1:1 ported FighterAJManager and MayaAnimExporter.
        
        Direct port of HSDCliAnimExporter/Program.cs
        """
        print(f"Exporting animations from: {aj_path}")
        print(f"Using base file: {base_path}")
        
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Load base file to get joint count using 1:1 ported HSDRawFile
        try:
            base_file = HSDRawFile(file_path=base_path)
        except Exception as e:
            print(f"Failed to load base file: {e}")
            return False
        
        # Find JOBJ and count joints
        joint_count = 0
        for r in base_file.roots:
            if r.data and r.data._s:
                try:
                    jobj = HSDJOBJ(r.data._s)
                    tree = jobj.tree_list
                    if len(tree) > joint_count:
                        joint_count = len(tree)
                except:
                    pass
        
        print(f"Found {joint_count} joints in base file")
        
        # Load AJ file
        try:
            with open(aj_path, 'rb') as f:
                aj_data = f.read()
        except Exception as e:
            print(f"Failed to load AJ file: {e}")
            return False
        
        # Use 1:1 ported FighterAJManager
        print(f"AJ file size: {len(aj_data)} bytes")
        aj_manager = FighterAJManager()
        aj_manager.scan_aj_data(aj_data)
        
        symbols = aj_manager.get_animation_symbols()
        print(f"Found {len(symbols)} animations")
        
        if len(symbols) == 0:
            print("Warning: No animations found in AJ file")
            return False
        
        # Export each animation using 1:1 ported MayaAnimExporter
        exported_count = 0
        for symbol in symbols:
            anim_data = aj_manager.get_animation_data(symbol)
            if not anim_data:
                continue
            
            # Clean symbol name for filename
            clean_name = symbol.replace(":", "_").replace("/", "_").replace("\\", "_")
            anim_path = output_dir / f"{clean_name}.anim"
            
            try:
                MayaAnimExporter.export_animation(str(anim_path), anim_data, symbol)
                exported_count += 1
                if exported_count % 20 == 0:
                    print(f"  Exported {exported_count}/{len(symbols)} animations...")
            except Exception as e:
                print(f"  Warning: Failed to export {symbol}: {e}")
        
        print(f"✓ Exported {exported_count} animations to {output_dir}")
        return exported_count > 0


def main():
    """CLI entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Export HSD .dat files (1:1 port)")
    parser.add_argument("dat_path", help="Path to the .dat file")
    parser.add_argument("-o", "--output", default="./output", help="Output directory")
    parser.add_argument("-n", "--name", default="character", help="Character name")
    parser.add_argument("--anim", help="Animation AJ.dat file")
    
    args = parser.parse_args()
    
    exporter = HSDExporter()
    
    if args.anim:
        success = exporter.export_animations(args.dat_path, args.anim, args.output)
    else:
        success = exporter.export_model(args.dat_path, args.name, args.output)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
