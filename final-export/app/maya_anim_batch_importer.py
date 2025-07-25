#!/usr/bin/env python3
"""
Maya Animation Batch Importer with SMD Base Rig and DAE Mesh Replacement

This script combines multiple Maya .anim files with a single .smd file and a DAE file for
mesh replacement to create a .blend file with all animations as separate actions in the NLA editor.
It can also export the model and animations to glTF 2.0 format in various formats.

Usage:
    blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim_folder/ output.blend
    blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim1.anim anim2.anim output.blend
    blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim_folder/ output.blend --gltf
    blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim_folder/ output.blend --glb
    blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim_folder/ output.blend --gltf-embedded

Export Options:
    --gltf           Export to glTF format (separate JSON + BIN files)
    --gltf-embedded  Export to glTF format with all data embedded in a single JSON file
    --glb            Export to GLB format (single binary file)

Notes:
    This script has been updated to include DAE mesh replacement before animation import.
    Key features:
    
    1. Import base SMD skeleton/rig
    2. Replace mesh with DAE mesh while preserving skeleton
    3. Import animations from Maya .anim files
    4. Create NLA tracks for each animation
    5. Export to glTF 2.0 format with all animations embedded in various formats
"""

import sys
import os
import json
import time
from pathlib import Path
from typing import List, Dict, Any

# Add current directory to path for imports
script_dir = Path(__file__).parent.absolute()
sys.path.insert(0, str(script_dir))

# Global flags
IN_BLENDER = False

# Try to import Blender modules
try:
    import bpy
    import bmesh
    from mathutils import Vector, Matrix, Euler, Quaternion
    from math import radians, degrees, tan, pi, atan2, sin, cos
    import math
    import re
    IN_BLENDER = True
    print("Successfully imported Blender modules")
except ImportError as e:
    print(f"Error: Failed to import Blender modules: {e}")
    print("This script must be run with Blender's Python interpreter.")
    print("Use: blender --background --python maya_anim_batch_importer.py -- base_rig.smd anim_folder/ output.blend")
    sys.exit(1)

# Import our custom modules
try:
    from anim_converter import ANIMFile, ANIMKey, ANIMTrack, ANIMNode, ANIMHeader
    from smd_to_blend_cli import SMDToBlendCLI
    print("Successfully imported animation converter modules")
except ImportError as e:
    print(f"Error: Could not import required modules: {e}")
    print("Make sure anim_converter.py and smd_to_blend_cli.py are in the same directory")
    sys.exit(1)


class MayaAnimBatchImporter:
    """
    Combines multiple Maya .anim files with an SMD base rig to create a .blend file
    with all animations as separate NLA actions.
    """
    
    def __init__(self):
        self.base_armature = None
        self.imported_actions = []
        self.bone_mapping = {}  # This will not be reused across animations anymore
        self.start_time = time.time()
        
        # Clear any existing animation data in the Blender scene
        self.clear_scene_animation_data()
    
    def import_base_smd(self, smd_path: str) -> bool:
        """Import the base SMD file to create the armature"""
        print(f"\n=== IMPORTING BASE SMD RIG ===")
        print(f"SMD file: {smd_path}")
        
        # Clear the scene first
        bpy.ops.wm.read_factory_settings(use_empty=True)
        
        # Use the existing SMD to Blend CLI converter
        converter = SMDToBlendCLI()
        
        # Initialize Blender scene
        job_name = Path(smd_path).stem
        converter.initialize_blender_scene(job_name)
        
        # Convert SMD (this will create the armature and mesh)
        success = converter.convert_smd_to_blend(smd_path, "temp.blend")
        
        if not success:
            print("Failed to import base SMD file")
            return False
        
        # Find and select ONLY the armature, remove extra objects
        armatures = [obj for obj in bpy.context.scene.objects if obj.type == 'ARMATURE']
        
        if not armatures:
            print("Error: No armature found after SMD import")
            return False
        
        # Use the first armature found
        self.base_armature = armatures[0]
        
        # Remove duplicate objects (keep only one of each type)
        objects_by_type = {}
        for obj in list(bpy.context.scene.objects):
            obj_type = obj.type
            if obj_type not in objects_by_type:
                objects_by_type[obj_type] = obj
            else:
                # Remove duplicate
                bpy.data.objects.remove(obj, do_unlink=True)
        
        # Make sure we have the remaining armature
        armatures = [obj for obj in bpy.context.scene.objects if obj.type == 'ARMATURE']
        if armatures:
            self.base_armature = armatures[0]
        
        print(f"✓ Base armature imported: {self.base_armature.name}")
        print(f"✓ Found {len(self.base_armature.data.bones)} bones")
        
        # Fix character orientation - rotate 90 degrees on Y-axis and apply
        print("✓ Fixing character orientation...")
        self.fix_character_orientation()
        
        # Set up for animation import
        bpy.context.view_layer.objects.active = self.base_armature
        self.base_armature.select_set(True)
        
        return True

    def replace_mesh_with_dae(self, dae_path: str) -> bool:
        """Replace the existing mesh with a mesh from a DAE file using the BlendDAEMeshReplacer class"""
        from blend_dae_mesh_replacer import BlendDAEMeshReplacer
        print(f"\n=== REPLACING MESH WITH DAE ===")
        print(f"DAE file: {dae_path}")

        try:
            # Create a temporary blend file to hold the current state
            temp_blend = "temp_for_replacement.blend"
            bpy.ops.wm.save_as_mainfile(filepath=temp_blend)
            
            # Create the replacer
            replacer = BlendDAEMeshReplacer()
            
            # The current scene is already our "loaded blend file" with the SMD
            # Just set the original armature reference
            replacer.original_armature = self.base_armature
            
            # Execute the mesh replacement steps directly
            print("Step 1: Removing existing meshes")
            if not replacer.remove_existing_meshes():
                print("Failed to remove existing meshes")
                return False
                
            print("Step 2: Importing DAE file")
            if not replacer.import_dae_file(dae_path):
                print("Failed to import DAE file")
                return False
                
            print("Step 3: Clearing parent from imported meshes")
            if not replacer.clear_parent_from_meshes():
                print("Failed to clear parent from mesh pieces")
                return False
                
            print("Step 4: Deleting imported armature")
            if not replacer.delete_imported_armature():
                print("Failed to delete imported armature")
                return False
                
            print("Step 5: Cleaning original skeleton (keeping only JOB bones)")
            if not replacer.clean_original_skeleton():
                print("Failed to clean original skeleton")
                return False
                
            print("Step 6: Parenting imported meshes to cleaned skeleton")
            if not replacer.parent_meshes_to_skeleton():
                print("Failed to parent meshes to skeleton")
                return False
                
            print("Step 7: Cleaning up scene")
            replacer.cleanup_scene()
            
            # Refresh the base_armature reference since skeleton cleaning might have changed it
            self.base_armature = replacer.original_armature
            
            print("✓ Successfully replaced mesh with DAE")
            return True

        except Exception as e:
            print(f"Error during DAE mesh replacement: {e}")
            import traceback
            traceback.print_exc()
            return False

    def create_bone_mapping(self, anim_bones: List[str]) -> Dict[str, str]:
        """Create mapping between animation bone names and armature bone names"""
        armature_bones = [bone.name for bone in self.base_armature.data.bones]
        mapping = {}
        
        print(f"\n=== CREATING BONE MAPPING ===")
        print(f"Animation bones: {len(anim_bones)}")
        print(f"Armature bones: {len(armature_bones)}")
        
        # First pass: exact matches
        for anim_bone in anim_bones:
            if anim_bone in armature_bones:
                mapping[anim_bone] = anim_bone
        
        # Second pass: case-insensitive matches
        unmapped_anim = [bone for bone in anim_bones if bone not in mapping]
        for anim_bone in unmapped_anim:
            anim_lower = anim_bone.lower()
            for armature_bone in armature_bones:
                if armature_bone.lower() == anim_lower and anim_bone not in mapping:
                    mapping[anim_bone] = armature_bone
                    break
        
        # Third pass: partial matches and common variations
        unmapped_anim = [bone for bone in anim_bones if bone not in mapping]
        for anim_bone in unmapped_anim:
            anim_lower = anim_bone.lower()
            
            # Try without prefixes/suffixes
            anim_clean = anim_lower.replace('jnt_', '').replace('joint_', '').replace('bone_', '')
            
            for armature_bone in armature_bones:
                armature_lower = armature_bone.lower()
                armature_clean = armature_lower.replace('jnt_', '').replace('joint_', '').replace('bone_', '')
                
                # Check cleaned names
                if anim_clean == armature_clean and anim_bone not in mapping:
                    mapping[anim_bone] = armature_bone
                    break
                
                # Check if one contains the other
                if (anim_clean in armature_clean or armature_clean in anim_clean) and anim_bone not in mapping:
                    mapping[anim_bone] = armature_bone
                    break
        
        print(f"✓ Mapped {len(mapping)} bones")
        if len(mapping) < len(anim_bones):
            unmapped = [bone for bone in anim_bones if bone not in mapping]
            print(f"⚠ Unmapped bones ({len(unmapped)}): {unmapped[:5]}{'...' if len(unmapped) > 5 else ''}")
        
        return mapping
    
    def apply_rest_pose_compensation(self, armature_obj) -> Dict[str, Dict[str, Vector]]:
        """Calculate rest pose compensation values for each bone"""
        compensation = {}
        
        for bone in armature_obj.data.bones:
            # Calculate bone's local transform relative to parent
            if bone.parent:
                mtx = bone.parent.matrix_local.inverted() @ bone.matrix_local
            else:
                mtx = bone.matrix_local
            
            tra, rot, sca = mtx.decompose()
            eul = rot.to_euler()
            
            compensation[bone.name] = {
                'translation': tra,
                'rotation': eul,
                'scale': sca
            }
        
        return compensation
    
    def import_maya_animation(self, anim_path: str, action_name: str = None) -> bool:
        """Import a single Maya .anim file as a Blender action"""
        print(f"\n--- Importing animation: {Path(anim_path).name} ---")
        
        # --- TRUE ISOLATION: Reset pose and clear action before import ---
        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.ops.object.select_all(action='DESELECT')
        self.base_armature.select_set(True)
        bpy.context.view_layer.objects.active = self.base_armature
        if self.base_armature.animation_data:
            self.base_armature.animation_data.action = None
        bpy.ops.object.mode_set(mode='POSE')
        bpy.ops.pose.select_all(action='SELECT')
        bpy.ops.pose.transforms_clear()
        bpy.ops.pose.loc_clear()
        bpy.ops.pose.rot_clear()
        bpy.ops.pose.scale_clear()
        for pose_bone in self.base_armature.pose.bones:
            pose_bone.rotation_mode = 'XYZ'
        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.context.view_layer.update()
        # --- END TRUE ISOLATION ---
        
        # Parse the .anim file
        anim_file = ANIMFile()
        if not anim_file.parse_file(anim_path):
            print(f"✗ Failed to parse {anim_path}")
            return False
        
        # Determine action name
        if not action_name:
            action_name = Path(anim_path).stem
        print(f"Creating action: {action_name}")
        
        # Create bone mapping for this specific animation
        anim_bones = [node.name for node in anim_file.animnodes]
        this_anim_bone_mapping = self.create_bone_mapping(anim_bones)
        
        # Remove any existing action with this name
        if action_name in bpy.data.actions:
            print(f"Removing existing action: {action_name}")
            bpy.data.actions.remove(bpy.data.actions[action_name])
        action = bpy.data.actions.new(action_name)
        
        # Set up animation data
        if self.base_armature.animation_data is None:
            self.base_armature.animation_data_create()
        self.base_armature.animation_data.action = action
        
        # Set frame range
        bpy.context.scene.frame_start = anim_file.header.start_time
        bpy.context.scene.frame_end = anim_file.header.end_time
        
        # Track type mapping
        track_type_map = {
            'translate': 'location',
            'rotate': 'rotation_euler',
            'scale': 'scale'
        }
        
        bpy.ops.object.mode_set(mode='POSE')
        for pose_bone in self.base_armature.pose.bones:
            pose_bone.rotation_mode = 'XYZ'
            
        imported_tracks = 0
        
        # Completely new implementation based on importer_that_works.py
        # Using a more direct approach to keyframe importing
        bones = [b.name for b in self.base_armature.data.bones]
        
        # Track type and interpolation type mappings
        track_type = {
            'translate': 'location', 
            'rotate': 'rotation_euler',
            'scale': 'scale'
        }
        intpl_type = {
            'step': 'CONSTANT', 
            'linear': 'LINEAR', 
            'spline': 'BEZIER',
            'fixed': 'BEZIER',
            'auto': 'BEZIER'
        }
        
        for node in anim_file.animnodes:
            bone_name = node.name
            
            # Find matching bone using the mapping
            if bone_name in this_anim_bone_mapping:
                target_bone_name = this_anim_bone_mapping[bone_name]
            else:
                continue
                
            # Skip if the bone doesn't exist in the armature
            if target_bone_name not in bones:
                continue
            
            # Create or get action group for the bone
            if target_bone_name not in action.groups:
                anim_group = action.groups.new(target_bone_name)
                anim_group.name = target_bone_name
            
            # Get bone transform in local space for compensation
            bone = self.base_armature.data.bones[target_bone_name]
            if bone.parent:
                mtx = bone.parent.matrix_local.inverted() @ bone.matrix_local
            else:
                mtx = bone.matrix_local
            tra, rot, sca = mtx.decompose()
            eul = rot.to_euler()
            
            # Make sure the pose bone is in the right rotation mode
            pose_bone = self.base_armature.pose.bones[target_bone_name]
            pose_bone.rotation_mode = 'XYZ'
            
            # Process each animation track
            for track in node.animtracks:
                control_type = track.get_control_type()
                if control_type not in track_type:
                    continue
                    
                component_index = track.get_component_index()
                data_path = f'pose.bones["{target_bone_name}"].{track_type[control_type]}'
                
                # Check if FCurve already exists, if so use it, otherwise create new one
                curve = action.fcurves.find(data_path, index=component_index)
                if curve is None:
                    curve = action.fcurves.new(data_path, 
                                              index=component_index,
                                              action_group=target_bone_name)
                
                # Process all keyframes for this track
                for key in track.animkeys:
                    # Insert keyframe
                    kf = curve.keyframe_points.insert(key.input, key.output)
                    
                    # Apply bone transform compensation - this is critical for correct import
                    if control_type == 'translate':
                        kf.co[1] -= tra[component_index]
                    if control_type == 'rotate':
                        kf.co[1] -= eul[component_index]
                    if control_type == 'scale':
                        kf.co[1] *= sca[component_index]
                        
                    # Set interpolation
                    if key.outtan in intpl_type:
                        kf.interpolation = intpl_type[key.outtan]
                    else:
                        kf.interpolation = 'BEZIER'  # Default to bezier if unknown
                    
                    # Handle Bezier tangents
                    if kf.interpolation == 'BEZIER':
                        handle_left_angle = key.t1
                        handle_right_angle = key.t2
                        weight_left = key.w1
                        weight_right = key.w2
                        
                        handle_left_offset = Vector((1, tan(handle_left_angle * pi / 180)))
                        handle_right_offset = Vector((1, tan(handle_right_angle * pi / 180)))
                        
                        handle_left_offset = handle_left_offset.normalized() * weight_left
                        handle_right_offset = handle_right_offset.normalized() * weight_right
                        
                        co = kf.co
                        
                        if key.intan == "auto" and key.outtan == "auto":
                            kf.handle_left_type = "AUTO"
                        else:
                            kf.handle_left_type = "FREE"
                            kf.handle_left = (co[0] - handle_left_offset[0], co[1] - handle_left_offset[1])
                       
                        if key.intan == "auto" and key.outtan == "auto":
                            kf.handle_right_type = "AUTO"
                        else:
                            kf.handle_right_type = "FREE"
                            kf.handle_right = (co[0] + handle_right_offset[0], co[1] + handle_right_offset[1])
                
                # Adjust handle weights based on key distances (HSD style)
                for i in range(len(curve.keyframe_points)):
                    keyframe = curve.keyframe_points[i]
                    co = keyframe.co
                    
                    if keyframe.handle_left_type != 'AUTO' and i > 0:
                        keyframe_left = curve.keyframe_points[i-1]
                        offset = abs(co[0] - keyframe_left.co[0])
                        keyframe.handle_left = (co[0] - (1.0/3.0) * offset, 
                                              co[1] + (keyframe.handle_left[1] - co[1]) * offset/3.0)
                                              
                    if keyframe.handle_right_type != 'AUTO' and i < len(curve.keyframe_points) - 1:
                        keyframe_right = curve.keyframe_points[i+1]
                        offset = abs(co[0] - keyframe_right.co[0])
                        keyframe.handle_right = (keyframe_right.co[0] - (2.0/3.0) * (keyframe_right.co[0] - co[0]), 
                                               co[1] + (keyframe.handle_right[1] - co[1]) * offset/3.0)
                
                imported_tracks += 1
        
        bpy.ops.object.mode_set(mode='OBJECT')
        print(f"✓ Imported {imported_tracks} animation tracks for {action_name}")
        self.imported_actions.append(action)
        
        # --- TRUE ISOLATION: Clear action and pose after import ---
        if self.base_armature.animation_data:
            self.base_armature.animation_data.action = None
        bpy.ops.object.mode_set(mode='POSE')
        bpy.ops.pose.select_all(action='SELECT')
        bpy.ops.pose.transforms_clear()
        bpy.ops.pose.loc_clear()
        bpy.ops.pose.rot_clear()
        bpy.ops.pose.scale_clear()
        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.context.view_layer.update()
        # --- END TRUE ISOLATION ---
        
        print(f"Action '{action.name}' has {len(action.fcurves)} FCurves")
        return True
    
    def _apply_bezier_handles(self, keyframe, anim_key: ANIMKey):
        """Apply Bezier handle data to a keyframe based on the animation key's tangent values."""
        # Use the exact tangent data from the animation key
        handle_left_angle = anim_key.t1
        handle_right_angle = anim_key.t2
        weight_left = anim_key.w1
        weight_right = anim_key.w2
        
        handle_left_offset = Vector((1, tan(handle_left_angle * pi / 180)))
        handle_right_offset = Vector((1, tan(handle_right_angle * pi / 180)))
        
        handle_left_offset = handle_left_offset.normalized() * weight_left
        handle_right_offset = handle_right_offset.normalized() * weight_right
        
        co = keyframe.co
        
        if anim_key.intan == "auto" and anim_key.outtan == "auto":
            keyframe.handle_left_type = "AUTO"
        else:
            keyframe.handle_left_type = "FREE"
            keyframe.handle_left = (co[0] - handle_left_offset[0], co[1] - handle_left_offset[1])
       
        if anim_key.intan == "auto" and anim_key.outtan == "auto":
            keyframe.handle_right_type = "AUTO"
        else:
            keyframe.handle_right_type = "FREE"
            keyframe.handle_right = (co[0] + handle_right_offset[0], co[1] + handle_right_offset[1])
        
    def _adjust_bezier_handles(self, fcurve):
        """Adjust Bezier handles based on HSD-style distance calculations."""
        # Adjust handle weights based on key distances (HSD style)
        for i in range(len(fcurve.keyframe_points)):
            keyframe = fcurve.keyframe_points[i]
            co = keyframe.co 

            if keyframe.handle_left_type != 'AUTO' and i > 0:
                keyframe_left = fcurve.keyframe_points[i-1]
                offset = abs(co[0] - keyframe_left.co[0]) 
                keyframe.handle_left = (co[0] - (1.0/3.0) * offset, 
                                       co[1] + (keyframe.handle_left[1] - co[1]) * offset/3.0)
                                       
            if keyframe.handle_right_type != 'AUTO' and i < len(fcurve.keyframe_points) - 1:
                keyframe_right = fcurve.keyframe_points[i+1]
                offset = abs(co[0] - keyframe_right.co[0])
                keyframe.handle_right = (keyframe_right.co[0] - (2.0/3.0) * (keyframe_right.co[0] - co[0]),
                                        co[1] + (keyframe.handle_right[1] - co[1]) * offset/3.0)
        fcurve.update()
    
    def setup_nla_editor(self):
        """Set up the NLA editor with all imported actions for individual playback"""
        print(f"\n=== SETTING UP NLA EDITOR ===")
        if not self.imported_actions:
            print("No actions to add to NLA")
            return
        # Ensure we have animation data
        if self.base_armature.animation_data is None:
            self.base_armature.animation_data_create()
        # Clear any existing NLA tracks first
        while self.base_armature.animation_data.nla_tracks:
            self.base_armature.animation_data.nla_tracks.remove(self.base_armature.animation_data.nla_tracks[0])
        # Set the first action as active (for immediate preview)
        if self.imported_actions:
            self.base_armature.animation_data.action = self.imported_actions[0]
            print(f"✓ Set active action: {self.imported_actions[0].name}")
        # Create NLA tracks for each animation (but muted by default)
        for i, action in enumerate(self.imported_actions):
            track = self.base_armature.animation_data.nla_tracks.new()
            track.name = action.name
            track.mute = True  # Mute by default so active action plays
            # Find the last keyframe for this action
            last_key = None
            first_key = None
            for fc in action.fcurves:
                if fc.keyframe_points:
                    kfs = [kp.co[0] for kp in fc.keyframe_points]
                    max_kf = max(kfs)
                    min_kf = min(kfs)
                    if last_key is None or max_kf > last_key:
                        last_key = max_kf
                    if first_key is None or min_kf < first_key:
                        first_key = min_kf
            if last_key is None:
                start_frame = 1
                end_frame = 30
            else:
                start_frame = int(first_key)
                end_frame = int(last_key)
            # Create NLA strip covering only the action's real keyframes
            strip = track.strips.new(action.name, start_frame, action)
            strip.action = action
            strip.frame_start = start_frame
            strip.frame_end = end_frame
            strip.action_frame_start = start_frame
            strip.action_frame_end = end_frame
            strip.scale = 1.0
            print(f"✓ Added NLA track: {action.name} (frames {start_frame}-{end_frame}, muted)")
        # Set scene frame range ONLY to the first animation's range
        if self.imported_actions:
            # Use first imported action's real keyframes
            first_action = self.imported_actions[0]
            first_key = None
            last_key = None
            for fc in first_action.fcurves:
                if fc.keyframe_points:
                    kfs = [kp.co[0] for kp in fc.keyframe_points]
                    max_kf = max(kfs)
                    min_kf = min(kfs)
                    if last_key is None or max_kf > last_key:
                        last_key = max_kf
                    if first_key is None or min_kf < first_key:
                        first_key = min_kf
            if first_key is not None and last_key is not None:
                bpy.context.scene.frame_start = int(first_key)
                bpy.context.scene.frame_end = int(last_key)
            else:
                bpy.context.scene.frame_start = 1
                bpy.context.scene.frame_end = 30
        print(f"✓ NLA setup complete with {len(self.imported_actions)} actions")
        print(f"✓ Active action: {self.base_armature.animation_data.action.name if self.base_armature.animation_data.action else 'None'}")
        print(f"✓ To play individual animations:")
        print(f"  - Use Action Editor to select different actions")
        print(f"  - Or unmute specific NLA tracks and mute others")
        print(f"  - Active action will play by default")
    
    def batch_import_animations(self, anim_paths: List[str]) -> int:
        """Import multiple animation files"""
        print(f"\n=== BATCH IMPORTING {len(anim_paths)} ANIMATIONS ===")
        
        # Reset any state before batch importing
        self.imported_actions = []
        
        success_count = 0
        for anim_path in anim_paths:
            # Clear scene state for this animation
            self.reset_armature_state()
            
            # Import the animation
            if self.import_maya_animation(anim_path):
                success_count += 1
            else:
                print(f"✗ Failed to import {anim_path}")
            
            # Force a view update to ensure changes are applied
            bpy.context.view_layer.update()
        
        print(f"\n✓ Successfully imported {success_count}/{len(anim_paths)} animations")
        return success_count
    
    def save_blend_file(self, output_path: str) -> bool:
        """Save the final .blend file"""
        print(f"\n=== SAVING BLEND FILE ===")
        
        try:
            # Ensure output directory exists
            output_dir = os.path.dirname(output_path)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir, exist_ok=True)
            
            # Save the file
            bpy.ops.wm.save_as_mainfile(filepath=output_path)
            print(f"✓ Saved .blend file: {output_path}")
            
            # Print summary
            elapsed = time.time() - self.start_time
            print(f"\n=== SUMMARY ===")
            print(f"Base SMD: Imported successfully")
            print(f"Animations: {len(self.imported_actions)} imported")
            print(f"Output file: {output_path}")
            print(f"Total time: {elapsed:.2f} seconds")
            
            return True
        except Exception as err:
            print(f"✗ Error saving .blend file: {err}")
            return False
    
    def fix_character_orientation(self):
        """Fix character orientation by rotating 90 degrees on Y-axis and applying rotation"""
        print("=== FIXING CHARACTER ORIENTATION ===")
        
        # Ensure we're in object mode
        bpy.ops.object.mode_set(mode='OBJECT')
        
        # Clear selection and select the armature
        bpy.ops.object.select_all(action='DESELECT')
        self.base_armature.select_set(True)
        bpy.context.view_layer.objects.active = self.base_armature
        
        # Store original rotation for reference
        original_rotation = self.base_armature.rotation_euler.copy()
        print(f"Original rotation: {[round(degrees(x), 2) for x in original_rotation]}")
        
        # Rotate 90 degrees on X-axis (in radians)
        self.base_armature.rotation_euler[0] = radians(90)  # Set explicitly rather than adding
        
        # Update the scene
        bpy.context.view_layer.update()
        
        new_rotation = self.base_armature.rotation_euler.copy()
        print(f"New rotation: {[round(degrees(x), 2) for x in new_rotation]}")
        
        # Apply the rotation transform
        print("Applying rotation transform...")
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
        
        # Also apply to any mesh objects that might be parented
        for obj in bpy.context.scene.objects:
            if obj.type == 'MESH' and obj.parent == self.base_armature:
                obj.select_set(True)
                bpy.context.view_layer.objects.active = obj
                print(f"Applying rotation to mesh: {obj.name}")
                bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
                obj.select_set(False)
        
        # Reselect the armature
        self.base_armature.select_set(True)
        bpy.context.view_layer.objects.active = self.base_armature
        
        print("✓ Character orientation fixed (90° X rotation applied)")
        print("✓ All transforms applied to armature and mesh objects")
    
    def reset_armature_state(self):
        """Reset the armature pose to the rest position and clear animation data"""
        print("Resetting armature state...")
        
        # Ensure we're in object mode
        bpy.ops.object.mode_set(mode='OBJECT')
        
        # Clear selection and select armature
        bpy.ops.object.select_all(action='DESELECT')
        self.base_armature.select_set(True)
        bpy.context.view_layer.objects.active = self.base_armature
        
        # Remove all existing actions not in imported_actions
        for action in list(bpy.data.actions):
            if action not in self.imported_actions:
                bpy.data.actions.remove(action, do_unlink=True)


        # Clear existing animation data
        if self.base_armature.animation_data:
            # Store any action to prevent accidental deletion
            current_action = self.base_armature.animation_data.action
            self.base_armature.animation_data.action = None
            
            # Clear all NLA tracks
            while self.base_armature.animation_data.nla_tracks:
                self.base_armature.animation_data.nla_tracks.remove(self.base_armature.animation_data.nla_tracks[0])
            
            # Remove all FCurves
            if current_action and current_action.fcurves:
                for fc in list(current_action.fcurves):
                    current_action.fcurves.remove(fc)
        
        # Remove any residual FCurves attached to the armature
        if self.base_armature.animation_data:
            action = self.base_armature.animation_data.action
            if action and action.fcurves:
                for fc in list(action.fcurves):
                    action.fcurves.remove(fc)

        # Switch to pose mode to reset the pose
        bpy.ops.object.mode_set(mode='POSE')
        
        # Reset pose to rest position
        bpy.ops.pose.select_all(action='SELECT')
        bpy.ops.pose.transforms_clear()
        bpy.ops.pose.loc_clear()
        bpy.ops.pose.rot_clear()
        bpy.ops.pose.scale_clear()
        
        # Ensure all bones have XYZ rotation mode
        for pose_bone in self.base_armature.pose.bones:
            pose_bone.rotation_mode = 'XYZ'
        
        # Back to object mode
        bpy.ops.object.mode_set(mode='OBJECT')
        
        # Force scene update to ensure changes take effect
        bpy.context.view_layer.update()
        
        print("✓ Armature state reset completely")
    
    def complete_animation_isolation(self):
        """Completely isolate the armature for clean animation import"""
        print("=== COMPLETE ANIMATION ISOLATION ===")
        
        # Ensure we're in object mode
        bpy.ops.object.mode_set(mode='OBJECT')
        
        # Clear all selections
        bpy.ops.object.select_all(action='DESELECT')
        
        # Remove ALL animation data from the armature
        if self.base_armature.animation_data:
            # Clear any active action
            self.base_armature.animation_data.action = None
            
            # Clear all NLA tracks
            while self.base_armature.animation_data.nla_tracks:
                self.base_armature.animation_data.nla_tracks.remove(self.base_armature.animation_data.nla_tracks[0])
        
        # Select and activate the armature
        self.base_armature.select_set(True)
        bpy.context.view_layer.objects.active = self.base_armature
        
        # Switch to pose mode and completely reset pose
        bpy.ops.object.mode_set(mode='POSE')
        bpy.ops.pose.select_all(action='SELECT')
        
        # Clear all transforms
        bpy.ops.pose.transforms_clear()
        bpy.ops.pose.loc_clear()
        bpy.ops.pose.rot_clear()
        bpy.ops.pose.scale_clear()
        
        # Ensure all bones use XYZ Euler rotation
        for pose_bone in self.base_armature.pose.bones:
            pose_bone.rotation_mode = 'XYZ'
            # Explicitly reset all transform properties
            pose_bone.location = Vector((0, 0, 0))
            pose_bone.rotation_euler = Euler((0, 0, 0), 'XYZ')
            pose_bone.scale = Vector((1, 1, 1))
        
        # Force update the scene
        bpy.context.view_layer.update()
        
        # Back to object mode
        bpy.ops.object.mode_set(mode='OBJECT')
        
        print("✓ Complete animation isolation applied")

    def clear_scene_animation_data(self):
        """Clear all animation data from the Blender scene"""
        print("Clearing all animation data from the scene...")
        
        # Clean up any existing actions
        for action in list(bpy.data.actions):
            bpy.data.actions.remove(action, do_unlink=True)
        
        # Clean up any animation data on objects
        for obj in bpy.data.objects:
            if obj.animation_data:
                obj.animation_data_clear()

        if self.base_armature is not None:
            self.base_armature.animation_data_clear()

        print("✓ Scene animation data cleared")

    def export_to_gltf(self, output_path: str, format_type: str = 'GLTF_SEPARATE') -> bool:
        """Export the model with all animations to glTF 2.0 format
        
        Args:
            output_path: Path to save the file (will be modified for appropriate extension)
            format_type: Export format - 'GLTF_SEPARATE', 'GLTF_EMBEDDED' or 'GLB'
        """
        print(f"\n=== EXPORTING TO GLTF/GLB 2.0 ===")
        
        # Get output path with appropriate extension
        if format_type == 'GLB':
            # GLB format (single binary file)
            if output_path.lower().endswith('.blend'):
                output_path = output_path[:-6] + '.glb'
            elif not output_path.lower().endswith('.glb'):
                output_path = output_path + '.glb'
        else:
            # GLTF format (json + bin files)
            if output_path.lower().endswith('.blend'):
                output_path = output_path[:-6] + '.gltf'
            elif not output_path.lower().endswith('.gltf'):
                output_path = output_path + '.gltf'
        
        try:
            # Select the armature and any meshes
            bpy.ops.object.select_all(action='DESELECT')
            self.base_armature.select_set(True)
            
            # Also select any mesh objects that are parented to the armature
            for obj in bpy.context.scene.objects:
                if obj.type == 'MESH' and obj.parent == self.base_armature:
                    obj.select_set(True)
            
            # Set the armature as active
            bpy.context.view_layer.objects.active = self.base_armature
            
            # Setup proper animation for export
            # We need to push all actions to NLA strips for proper glTF export
            if self.base_armature.animation_data is None:
                self.base_armature.animation_data_create()
                
            # Clear any active action
            self.base_armature.animation_data.action = None
            
            # Clear existing NLA tracks
            while self.base_armature.animation_data.nla_tracks:
                self.base_armature.animation_data.nla_tracks.remove(self.base_armature.animation_data.nla_tracks[0])
            
            # Create NLA tracks for each animation
            print(f"Creating NLA tracks for {len(self.imported_actions)} actions...")
            for i, action in enumerate(self.imported_actions):
                print(f"  - Processing action '{action.name}' ({i+1}/{len(self.imported_actions)})")
                track = self.base_armature.animation_data.nla_tracks.new()
                track.name = action.name
                track.mute = False  # Don't mute for export
                
                # Find actual keyframe range
                first_key, last_key = None, None
                if action.fcurves:
                    all_keys = [kp.co[0] for fc in action.fcurves for kp in fc.keyframe_points]
                    if all_keys:
                        first_key = min(all_keys)
                        last_key = max(all_keys)

                if first_key is None or last_key is None:
                    start_frame, end_frame = 1, 30
                    print(f"    - Warning: No keyframes found for '{action.name}'. Using default frame range 1-30.")
                else:
                    start_frame, end_frame = int(first_key), int(last_key)
                    print(f"    - Frame range: {start_frame} to {end_frame}")
                    
                # Create NLA strip with proper frame range
                strip = track.strips.new(action.name, start_frame, action)
                strip.action = action
                strip.frame_start = start_frame
                strip.frame_end = end_frame
                strip.action_frame_start = start_frame
                strip.action_frame_end = end_frame
                strip.scale = 1.0
            
            # Make sure textures are properly packed before export
            self.ensure_textures_packed()
            
            # Make sure all materials are using nodes for proper export
            for mat in bpy.data.materials:
                if not mat.use_nodes:
                    mat.use_nodes = True
                    print(f"Enabled nodes for material: {mat.name}")
            
            # Export glTF settings - optimized for texture preservation
            export_settings = {
                'filepath': output_path,
                'export_format': format_type,
                # Animation settings
                'export_animations': True,
                'export_nla_strips': True,
                # Mesh settings
                'export_apply': False,  # Do not apply modifiers
                'export_extras': True,  # Include extra data
                # Texture and material settings
                'export_texcoords': True,
                'export_normals': True,
                'export_materials': 'EXPORT',  # Export materials
                'export_image_format': 'AUTO',  # Keep original format when possible
                # Include all data needed for textures
                'export_tangents': True
            }
            
            print(f"\nStarting glTF export to '{output_path}' with format '{format_type}'...")
            
            # Export to glTF/GLB
            bpy.ops.export_scene.gltf(**export_settings)
            
            format_name = "GLB" if format_type == 'GLB' else "glTF"
            print(f"✓ Exported to {format_name}: {output_path}")
            print(f"✓ Included {len(self.imported_actions)} animations in the {format_name} file")
            
            return True
        
        except Exception as e:
            print(f"✗ Error exporting to glTF/GLB: {e}")
            # Add more detailed error logging
            import traceback
            traceback.print_exc()
            return False

    def ensure_textures_packed(self):
        """Ensure all textures are packed before exporting"""
        print("\n=== ENSURING ALL TEXTURES ARE PACKED ===\n")
        
        try:
            # First attempt to pack all textures using Blender's built-in function
            print("Packing all textures...")
            bpy.ops.file.pack_all()
            
            # Verify all textures are actually packed
            unpacked_images = [img for img in bpy.data.images 
                              if img.source == 'FILE' and not img.packed_file]
            
            if unpacked_images:
                print(f"Warning: {len(unpacked_images)} textures still not packed after initial packing")
                
                # Look for textures in common locations
                dae_files = [f for f in bpy.data.files if f.lower().endswith('.dae')]
                texture_search_paths = []
                
                # Add directories from the current DAE files
                for dae_file in dae_files:
                    dae_dir = os.path.dirname(os.path.abspath(dae_file))
                    texture_search_paths.append(dae_dir)
                
                # Try to fix each unpacked texture
                for img in unpacked_images:
                    orig_path = img.filepath
                    img_name = os.path.basename(orig_path)
                    print(f"Trying to fix unpacked texture: {img_name} (path: {orig_path})")
                    
                    # Try each search path
                    for search_path in texture_search_paths:
                        potential_path = os.path.join(search_path, img_name)
                        if os.path.exists(potential_path):
                            try:
                                img.filepath = potential_path
                                img.reload()
                                img.pack()
                                print(f"  Fixed and packed texture: {img_name}")
                                break
                            except Exception as e:
                                print(f"  Error packing texture from {potential_path}: {e}")
            
            # Check again
            unpacked_count = len([img for img in bpy.data.images 
                                 if img.source == 'FILE' and not img.packed_file])
            
            if unpacked_count == 0:
                print("✓ All textures successfully packed")
            else:
                print(f"Warning: {unpacked_count} textures still not packed")
            
            # Print list of all images for debugging
            print("\nImage summary:")
            for img in bpy.data.images:
                if img.source == 'FILE':
                    packed_status = "PACKED" if img.packed_file else "NOT PACKED"
                    print(f"  - {img.name}: {img.filepath} ({packed_status})")
            
            return True
        except Exception as e:
            print(f"⚠ Error packing textures: {e}")
            import traceback
            traceback.print_exc()
            return False

def find_anim_files(path: str) -> List[str]:
    """Find all .anim files in a path (file or directory)"""
    path_obj = Path(path)
    
    if path_obj.is_file():
        if path_obj.suffix.lower() == '.anim':
            return [str(path_obj)]
        else:
            return []
    elif path_obj.is_dir():
        return [str(f) for f in path_obj.glob("*.anim")]
    else:
        return []


def main():
    """Main function"""
    # Parse Blender arguments
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        if not argv[0].endswith('blender') and not argv[0].endswith('blender.exe'):
            argv = argv[1:]
    
    # Check if we're in Blender
    if not IN_BLENDER:
        print("Error: This script must be run with Blender's Python interpreter.")
        print("Usage: blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim_folder/ output.blend")
        return 1
    
    # Parse arguments
    if len(argv) < 4:
        print("Error: Insufficient arguments")
        print("Usage: blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim_folder/ output.blend")
        print("   or: blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim1.anim anim2.anim output.blend")
        print("   or: blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim_folder/ output.blend --gltf")
        print("   or: blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim_folder/ output.blend --glb")
        print("   or: blender --background --python maya_anim_batch_importer.py -- base_rig.smd character.dae anim_folder/ output.blend --gltf-embedded")
        return 1
    
    # Check for export format flags
    export_format = None
    export_format_type = None
    
    if "--gltf" in argv:
        export_format = "gltf"
        export_format_type = "GLTF_SEPARATE"
        argv.remove("--gltf")
    
    if "--glb" in argv:
        export_format = "glb"
        export_format_type = "GLB"
        argv.remove("--glb")
    
    if "--gltf-embedded" in argv:
        export_format = "glb" 
        export_format_type = "GLB"
        argv.remove("--gltf-embedded")
    
    smd_path = argv[0]
    dae_path = argv[1]
    output_path = argv[-1]  # Last argument is always output
    anim_inputs = argv[2:-1]  # Everything between DAE and output
    
    # Validate SMD file
    if not Path(smd_path).exists():
        print(f"Error: SMD file '{smd_path}' not found")
        return 1
    
    if not Path(smd_path).suffix.lower() == '.smd':
        print(f"Error: '{smd_path}' is not a .smd file")
        return 1

    # Validate DAE file
    if not Path(dae_path).exists():
        print(f"Error: DAE file '{dae_path}' not found")
        return 1
    
    if not Path(dae_path).suffix.lower() == '.dae':
        print(f"Error: '{dae_path}' is not a .dae file")
        return 1
    
    # Find all animation files
    anim_files = []
    for anim_input in anim_inputs:
        found_files = find_anim_files(anim_input)
        anim_files.extend(found_files)
    
    if not anim_files:
        print("Error: No .anim files found")
        return 1
    
    print(f"Found {len(anim_files)} animation files:")
    for anim_file in anim_files:
        print(f"  - {Path(anim_file).name}")
    
    # Create the importer
    importer = MayaAnimBatchImporter()
    
    # Import base SMD
    if not importer.import_base_smd(smd_path):
        print("Failed to import base SMD file")
        return 1

    # If a DAE file is provided, perform the mesh replacement
    if dae_path:
        if not importer.replace_mesh_with_dae(dae_path):
            print("Failed to replace mesh with DAE file")
            return 1
    
    # Import all animations
    success_count = importer.batch_import_animations(anim_files)
    
    if success_count == 0:
        print("No animations were imported successfully")
        return 1
    
    # Set up NLA editor
    importer.setup_nla_editor()
    
    # Save the blend file
    if not importer.save_blend_file(output_path):
        return 1
    
    # Export to requested format if specified
    if export_format:
        print(f"\n=== EXPORTING TO {export_format.upper()} ===")
        if importer.export_to_gltf(output_path, export_format_type):
            print(f"✓ Successfully exported to {export_format.upper()} format")
        else:
            print(f"✗ Failed to export to {export_format.upper()} format")

    print(f"\n🎉 SUCCESS! Created {output_path} with mesh from {Path(dae_path).name} and {success_count} animations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
