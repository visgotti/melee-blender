from __future__ import print_function

"""
SMD to Blend CLI Converter
Converts SMD files to Blender .blend files using the existing SMD import logic.
"""

import sys
import os
import argparse
import time
import glob
from pathlib import Path

# Set environment variables for headless operation
os.environ["BLENDER_HEADLESS"] = "1"

# Make sure PYTHONPATH includes the directory containing this script
script_dir = Path(__file__).parent.absolute()
sys.path.insert(0, str(script_dir))
sys.path.insert(0, str(script_dir / "io_scene_valvesource"))

# Global flags to track if we're running inside Blender
IN_BLENDER = False

# Try to import Blender modules
try:
    import bpy
    import bmesh
    import collections
    from mathutils import Vector, Matrix, Euler, Quaternion
    from math import radians, ceil, pi
    
    IN_BLENDER = True
    print("Successfully imported Blender modules")
except ImportError as e:
    print(f"Error: Failed to import required modules: {e}")
    print("This script requires Blender to be installed and available as a Python module.")
    print("Please ensure you're running this script with Blender's Python interpreter.")
    print("Use: blender --background --python smd_to_blend_cli.py -- input.smd -o output.blend")
    sys.exit(1)

# Define constants for SMD types if not imported
if 'REF' not in globals():
    REF = 0x1  # Reference/mesh SMD
    PHYS = 0x3 # Physics collision mesh
    ANIM = 0x4 # Animation
    FLEX = 0x6 # Flex animation

# Define transform matrices
rx90 = Matrix.Rotation(radians(90), 4, 'X')
ry90 = Matrix.Rotation(radians(90), 4, 'Y')
rz90 = Matrix.Rotation(radians(90), 4, 'Z')
mat_BlenderToSMD = ry90 @ rz90  # for legacy support only

# KeyFrame class similar to what's used in the importer
class KeyFrame:
    def __init__(self):
        self.frame = 0
        self.pos = False
        self.rot = False
        self.matrix = Matrix()

# SmdInfo class to store SMD data during import
class SmdInfo:
    def __init__(self, job_name):
        self.jobName = job_name
        self.upAxis = 'Z'
        self.isDMX = 0  # 0 for SMD
        self.a = None  # Armature object
        self.m = None  # Mesh object
        self.file = None
        self.jobType = None
        self.startTime = 0.0
        self.boneIDs = {}  # ID-to-name mapping of bones
        self.bone_parents = {} # name-to-parent_id mapping
        self.phantomParentIDs = {}  # For bones that might not be in the reference skeleton


def getUpAxisMat(axis):
    """Get the matrix for the specified up axis"""
    if axis.upper() == 'X':
        return Matrix.Rotation(pi/2, 4, 'Y')
    if axis.upper() == 'Y':
        return Matrix.Rotation(pi/2, 4, 'X')
    if axis.upper() == 'Z':
        return Matrix()
    else:
        raise AttributeError(f"getUpAxisMat got invalid axis argument '{axis}'")


class SMDToBlendCLI:
    """CLI converter that extracts SMD import logic to convert SMD files to .blend files"""
    
    def __init__(self):
        self.smd = None
        self.existingBones = []
        
    def initialize_blender_scene(self, output_name):
        """Initialize a new Blender scene for the conversion"""
        # Clear existing data
        bpy.ops.wm.read_factory_settings(use_empty=True)
        
        # Set scene name
        bpy.context.scene.name = output_name
        
        # Configure headless environment
        self.setup_headless_env()
        
    def parse_quote_blocked_line(self, line, lower=True):
        """Parse a line handling quoted blocks and comments - from SmdImporter"""
        if line.startswith("//") or line.startswith("#"):
            return []
        
        words = []
        in_quote = False
        current_word = ""
        
        for char in line.strip():
            if char == '"':
                in_quote = not in_quote
            elif char == ' ' and not in_quote:
                if current_word:
                    words.append(current_word.lower() if lower else current_word)
                    current_word = ""
            else:
                current_word += char
        
        if current_word:
            words.append(current_word.lower() if lower else current_word)
            
        return words
    
    def scan_smd_type(self, file_path):
        """Determine what type of SMD file this is"""
        with open(file_path, 'r') as f:
            for line in f:
                if line.strip() == "triangles":
                    return REF  # Reference/mesh SMD
                elif line.strip() == "vertexanimation":
                    return FLEX  # Flex animation
        return ANIM  # Animation/pose SMD
    
    def create_armature(self, armature_name):
        """Create a new armature object - adapted from SmdImporter"""
        if bpy.context.active_object:
            bpy.ops.object.mode_set(mode='OBJECT', toggle=False)
            
        armature_data = bpy.data.armatures.new(armature_name)
        armature_obj = bpy.data.objects.new(armature_name, armature_data)
        
        armature_obj.show_in_front = True
        armature_data.display_type = 'STICK'
        
        bpy.context.scene.collection.objects.link(armature_obj)
        
        # Deselect all objects
        for obj in bpy.context.selected_objects:
            obj.select_set(False)
            
        armature_obj.select_set(True)
        bpy.context.view_layer.objects.active = armature_obj
        
        return armature_obj
    
    def read_nodes(self, file, smd_info):
        """Read the nodes (bones) section - adapted from SmdImporter"""
        smd_info.bone_parents = {}

        def add_bone(bone_id, name, parent_id):
            bpy.ops.object.mode_set(mode='EDIT', toggle=False)
            
            bone = smd_info.a.data.edit_bones.new(name)
            # Create bone identical to how the original importer does it
            bone.head = (0, 0, 0)
            bone.tail = (0, 5, 0)  # Blender removes zero-length bones, use exactly what import_smd.py uses
            
            smd_info.boneIDs[int(bone_id)] = bone.name
            smd_info.bone_parents[bone.name] = int(parent_id)
            
            return bone
        
        # Create new armature if needed
        if not smd_info.a:
            smd_info.a = self.create_armature(f"{smd_info.jobName}_skeleton")
            
        bpy.context.view_layer.objects.active = smd_info.a
        smd_info.a.hide_set(False)
        bpy.ops.object.mode_set(mode='EDIT', toggle=False)
        
        # Read bone definitions
        for line in file:
            line = line.strip()
            if line == "end" or not line:
                break
            if line.startswith("//") or line.startswith("#"):
                continue
                
            parts = self.parse_quote_blocked_line(line, lower=False)
            if len(parts) >= 3:
                bone_id, name, parent_id = parts[:3]
                add_bone(bone_id, name, parent_id)
        
        # Apply parent relationships
        for bone_name, parent_id in smd_info.bone_parents.items():
            if parent_id != -1 and parent_id in smd_info.boneIDs:
                parent_name = smd_info.boneIDs[parent_id]
                if parent_name in smd_info.a.data.edit_bones:
                    smd_info.a.data.edit_bones[bone_name].parent = smd_info.a.data.edit_bones[parent_name]
        
        bpy.ops.object.mode_set(mode='OBJECT')
        print(f"- Imported {len(smd_info.bone_parents)} bones")
    
    def read_skeleton(self, file, smd_info):
        """Read the skeleton (pose) section - adapted from SmdImporter"""
        if smd_info.jobType not in [REF, ANIM]:
            # Skip to end of section
            for line in file:
                if line.strip() == "end":
                    break
            return
            
        bpy.context.view_layer.objects.active = smd_info.a
        bpy.ops.object.mode_set(mode='POSE')
        
        num_frames = 0
        keyframes = collections.defaultdict(list)
        phantom_keyframes = collections.defaultdict(list)  # bones that aren't in the reference skeleton
        
        # Add phantom parent IDs dictionary if not present
        if not hasattr(smd_info, 'phantomParentIDs'):
            smd_info.phantomParentIDs = {}
        
        for line in file:
            line = line.strip()
            if line == "end" or not line:
                break
            if line.startswith("//") or line.startswith("#"):
                continue
                
            values = line.split()
            
            if values[0] == "time":
                if num_frames > 0 and smd_info.jobType == REF:
                    # Skip additional animation frames in reference SMD
                    self.warning(f"SMD {smd_info.jobName} contains animation data")
                    for skip_line in file:
                        if skip_line.strip() == "end":
                            break
                num_frames += 1
                continue
                
            # Read bone transformation data
            if len(values) >= 7:
                bone_id = int(values[0])
                pos = Vector([float(values[1]), float(values[2]), float(values[3])])
                rot = Euler([float(values[4]), float(values[5]), float(values[6])])
                
                # Create keyframe - store the raw matrix without any transformations
                keyframe = KeyFrame()
                keyframe.frame = num_frames - 1
                
                # Create the transformation matrix from position and rotation
                # Use the exact same matrix construction as the original importer
                keyframe.matrix = Matrix.Translation(pos) @ rot.to_matrix().to_4x4()
                keyframe.pos = keyframe.rot = True
                
                # Store keyframe by bone or ID
                try:
                    # Get bone from ID
                    bone_name = smd_info.boneIDs.get(bone_id)
                    if bone_name and bone_name in smd_info.a.pose.bones:
                        bone = smd_info.a.pose.bones[bone_name]
                        # Apply up-axis transform to root bones immediately, exactly as in import_smd.py
                        if smd_info.jobType == REF and not bone.parent:
                            keyframe.matrix = getUpAxisMat(smd_info.upAxis) @ keyframe.matrix
                        keyframes[bone].append(keyframe)
                    else:
                        # Store phantom keyframes for bones not in skeleton by ID
                        phantom_keyframes[bone_id].append(keyframe)
                except KeyError:
                    # Store phantom keyframes for bones not in skeleton by ID
                    phantom_keyframes[bone_id].append(keyframe)
        
        # Apply reference pose for mesh SMDs
        if smd_info.jobType == REF and keyframes:
            self.apply_frames(keyframes, 1, smd_info)
    
    def apply_frames(self, keyframes, num_frames, smd_info):
        """Apply keyframes to bones - adapted from SmdImporter"""
        if not keyframes:
            return
            
        bpy.context.scene.frame_start = 0
        bpy.context.scene.frame_end = num_frames - 1
        
        # Set rotation mode for all bones
        for bone in smd_info.a.pose.bones:
            bone.rotation_mode = 'XYZ'
            
        # Clear existing transforms to start fresh
        bpy.ops.object.mode_set(mode='POSE')
        for bone in smd_info.a.pose.bones:
            bone.matrix_basis.identity()
        
        # Set the matrices, replicating the logic from the original importer
        # to handle bones whose parents may not have keyframes.
        print("- Setting bone matrices for reference pose...")
        for bone, kf_list in keyframes.items():
            if kf_list:
                # The matrix from the SMD is the local matrix.
                # If the parent has no keyframe, we must manually apply the parent's transform.
                if bone.parent and not keyframes.get(bone.parent):
                    bone.matrix = bone.parent.matrix @ kf_list[0].matrix
                else:
                    # For root bones (or children of keyed bones), set the matrix directly.
                    # The up-axis correction for root bones was already applied in read_skeleton.
                    bone.matrix = kf_list[0].matrix

        # Apply pose to rest pose (do NOT apply any global rotation to the armature object)
        try:
            bpy.ops.object.mode_set(mode='POSE')
            bpy.ops.pose.armature_apply(selected=False)
            print("- Successfully applied armature pose")

            # Finalize bone orientation in edit mode to match the reference pose.
            bpy.ops.object.mode_set(mode='EDIT')
            length = 0.2
            for edit_bone in smd_info.a.data.edit_bones:
                # Set tail based on the new orientation after pose-to-rest
                direction = (edit_bone.tail - edit_bone.head).normalized()
                if direction.length > 0:
                    edit_bone.tail = edit_bone.head + direction * length
                else:
                    # Handle zero-length bones to avoid issues, give them a default orientation.
                    edit_bone.tail = edit_bone.head + Vector((0.0, length, 0.0))
            bpy.ops.object.mode_set(mode='OBJECT')
            print("- Finalized bone orientations in edit mode")
        except RuntimeError as e:
            print(f"Warning: Could not apply armature pose: {e}")
            bpy.ops.object.mode_set(mode='OBJECT')
            smd_info.a.data.update_tag()
            bpy.context.view_layer.update()
    
    def get_mesh_material(self, mat_name, mesh_obj):
        """Get or create a material - adapted from SmdImporter"""
        if not mat_name:
            mat_name = "Material"
            
        mesh_data = mesh_obj.data
        
        # Check if material already exists
        mat = bpy.data.materials.get(mat_name)
        if not mat:
            print(f"- New material: {mat_name}")
            mat = bpy.data.materials.new(mat_name)
            # Give it a random color
            import random
            rand_col = [random.uniform(0.4, 1) for _ in range(3)] + [1]
            mat.diffuse_color = rand_col
        
        # Add material to mesh if not already present
        if mat.name not in [m.name for m in mesh_data.materials]:
            mesh_data.materials.append(mat)
            
        # Find material index
        for i, mesh_mat in enumerate(mesh_data.materials):
            if mesh_mat.name == mat.name:
                return mat, i
                
        return mat, 0
    
    def read_triangles(self, file, smd_info):
        """Read the triangles (mesh) section - adapted from SmdImporter"""
        if smd_info.jobType not in [REF, PHYS]:
            # Skip to end of section
            for line in file:
                if line.strip() == "end":
                    break
            return
        
        mesh_name = smd_info.jobName
        if smd_info.jobType == REF and "reference" not in mesh_name.lower() and not mesh_name.lower().endswith("ref"):
            mesh_name += " ref"
            
        # Create mesh object
        mesh_data = bpy.data.meshes.new(mesh_name)
        mesh_obj = bpy.data.objects.new(mesh_name, mesh_data)
        mesh_obj.parent = smd_info.a
        bpy.context.scene.collection.objects.link(mesh_obj)
        
        smd_info.m = mesh_obj
        
        # Create vertex groups for bones
        for bone in smd_info.a.data.bones.values():
            mesh_obj.vertex_groups.new(name=bone.name)
            
        # Add armature modifier
        modifier = mesh_obj.modifiers.new(type="ARMATURE", name="Armature")
        modifier.object = smd_info.a
        
        # Initialize bmesh
        bm = bmesh.new()
        bm.from_mesh(mesh_data)
        weight_layer = bm.verts.layers.deform.new()
        uv_layer = bm.loops.layers.uv.new()
        
        count_polys = 0
        bad_weights = 0
        vert_map = {}
        normals = []
        
        current_material = None
        mat_ind = 0
        
        for line in file:
            line = line.strip()
            if line == "end" or not line:
                break
            if line.startswith("//") or line.startswith("#"):
                continue
                
            # Check if this is a material line (no numeric values at start)
            if not line[0].isdigit() and not line[0] == '-':
                # Material name
                current_material, mat_ind = self.get_mesh_material(line, mesh_obj)
                
                # Read triangle vertices
                vertex_count = 0
                face_uvs = []
                vert_keys = []
                
                for vert_line in file:
                    vert_line = vert_line.strip()
                    if vert_line == "end" or not vert_line or vert_line.startswith("//"):
                        if vert_line == "end":
                            # Put back the "end" line for outer loop
                            break
                        continue
                    # Check for next material
                    if not vert_line[0].isdigit() and not vert_line[0] == '-':
                        # This is the next material, back up
                        break
                        
                    values = vert_line.split()
                    if len(values) < 8:
                        continue
                        
                    vertex_count += 1
                    
                    # Parse vertex data
                    co = tuple(float(v) for v in values[1:4])
                    normal = tuple(float(v) for v in values[4:7])
                    uv = (float(values[7]), float(values[8]))
                    
                    normals.append(normal)
                    face_uvs.append(uv)
                    
                    # Parse weights
                    vert_weights = []
                    if len(values) > 10 and values[9] != "0":
                        # New-style weightmap
                        weight_count = int(values[9])
                        for i in range(10, 10 + (weight_count * 2), 2):
                            if i + 1 < len(values):
                                try:
                                    bone_id = int(values[i])
                                    weight = float(values[i + 1])
                                    if bone_id in smd_info.boneIDs:
                                        bone_name = smd_info.boneIDs[bone_id]
                                        vg_index = mesh_obj.vertex_groups.find(bone_name)
                                        if vg_index != -1:
                                            vert_weights.append((vg_index, weight))
                                except (ValueError, KeyError):
                                    bad_weights += 1
                    else:
                        # Old-style single bone weight
                        try:
                            bone_id = int(values[0])
                            if bone_id in smd_info.boneIDs:
                                bone_name = smd_info.boneIDs[bone_id]
                                vg_index = mesh_obj.vertex_groups.find(bone_name)
                                if vg_index != -1:
                                    vert_weights.append((vg_index, 1.0))
                        except (ValueError, KeyError):
                            bad_weights += 1
                    
                    vert_keys.append((co, tuple(vert_weights)))
                    
                    # Create face when we have 3 vertices
                    if vertex_count == 3:
                        def create_face(use_cache=True):
                            bm_verts = []
                            for vert_key in vert_keys:
                                bmv = vert_map.get(vert_key) if use_cache else None
                                if bmv is None:
                                    bmv = bm.verts.new(vert_key[0])
                                    for bone_idx, weight in vert_key[1]:
                                        bmv[weight_layer][bone_idx] = weight
                                    if use_cache:
                                        vert_map[vert_key] = bmv
                                bm_verts.append(bmv)
                            

                            face = bm.faces.new(bm_verts)
                            face.material_index = mat_ind
                            for i in range(3):
                                face.loops[i][uv_layer].uv = face_uvs[i]
                        
                        try:
                            create_face()
                        except ValueError:
                            # Face overlaps, try without cache
                            create_face(use_cache=False)
                        
                        count_polys += 1
                        vertex_count = 0
                        face_uvs.clear()
                        vert_keys.clear()
                        break
        
        # Apply bmesh to mesh
        bm.to_mesh(mesh_data)
        bm.free()
        mesh_data.update()
        
        if count_polys:
            # Set proper context for object operations
            try:
                # Try to deselect all objects safely with proper context
                for obj in bpy.context.selected_objects:
                    obj.select_set(False)
                    
                # Select our mesh and make it active
                mesh_obj.select_set(True)
                bpy.context.view_layer.objects.active = mesh_obj
                
                # Apply smooth shading
                bpy.ops.object.shade_smooth()
            except RuntimeError as e:
                # If context error occurs, try alternative approach
                print(f"- Note: Using alternative method for setting object properties: {e}")
                # Set smooth shading directly on the mesh
                mesh_data.use_auto_smooth = True
                for poly in mesh_data.polygons:
                    poly.use_smooth = True
            
            # Set custom normals
            if normals:
                mesh_data.normals_split_custom_set(normals)
            
            # Transform for different up axis orientations
            # Note: We don't apply general transform here because we handle it in the bone matrices
            # Instead, we only transform orphan meshes (no armature)
            if smd_info.upAxis != 'Z' and not smd_info.a:  # Only for meshes without armatures
                transform_matrix = None
                if smd_info.upAxis == 'Y':
                    transform_matrix = Matrix.Rotation(radians(90), 4, 'X')
                elif smd_info.upAxis == 'X':
                    transform_matrix = Matrix.Rotation(radians(90), 4, 'Y')
                
                if transform_matrix:
                    mesh_data.transform(transform_matrix)
                
                mesh_data.update()
        
        if bad_weights:
            print(f"- Warning: {bad_weights} bad weight assignments in {smd_info.jobName}")
        
        print(f"- Imported {count_polys} polygons")
    
    def convert_smd_to_blend(self, smd_path, output_path):
        """Main conversion function"""
        print(f"\nSMD TO BLEND CLI: Converting {os.path.basename(smd_path)}")
        
        # Initialize SMD info object
        job_name = os.path.splitext(os.path.basename(smd_path))[0]
        smd_info = SmdInfo(job_name)
        smd_info.jobType = None
        smd_info.upAxis = 'Z'  # Default up axis
        smd_info.boneIDs = {}
        smd_info.a = None  # Armature
        smd_info.m = None  # Mesh
        smd_info.texture_dir = os.path.dirname(smd_path)  # Store source directory for texture finding
        
        # Initialize Blender scene
        self.initialize_blender_scene(job_name)
        
        try:
            with open(smd_path, 'r') as file:
                # Read header
                header = None
                while True:
                    line = file.readline()
                    if not line:
                        break
                    header_parts = self.parse_quote_blocked_line(line)
                    if header_parts:
                        header = header_parts
                        break
                
                if not header or header != ["version", "1"]:
                    print("- Warning: Unexpected SMD version")
                
                # Determine SMD type if not already known
                if smd_info.jobType is None:
                    current_pos = file.tell()
                    smd_info.jobType = self.scan_smd_type(smd_path)
                    file.seek(current_pos)
                    
                    if smd_info.jobType == REF:
                        print("- This is a mesh")
                    elif smd_info.jobType == ANIM:
                        print("- This is a skeletal animation or pose")
                    elif smd_info.jobType == FLEX:
                        print("- This is a flex animation library")
                
                # Process SMD sections
                for line in file:
                    line = line.strip()
                    if line == "nodes":
                        self.read_nodes(file, smd_info)
                    elif line == "skeleton":
                        self.read_skeleton(file, smd_info)
                    elif line == "triangles":
                        self.read_triangles(file, smd_info)
                    elif line == "vertexanimation":
                        print("- Vertex animation section found but not implemented in CLI")
                        # Skip to end of section
                        for skip_line in file:
                            if skip_line.strip() == "end":
                                break
        
        except IOError as err:
            print(f"Error reading SMD file: {err}")
            return False
        
        # Save the blend file
        try:
            # Ensure output directory exists
            output_dir = os.path.dirname(output_path)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir, exist_ok=True)
            
            # Apply textures before saving
            self.find_and_apply_textures(smd_info)
                
            # Save the file
            bpy.ops.wm.save_as_mainfile(filepath=output_path)
            print(f"- Saved .blend file: {output_path}")
            return True
        except Exception as err:
            print(f"Error saving .blend file: {err}")
            return False

    def setup_headless_env(self):
        """Set up the environment for headless Blender operation"""
        try:
            if IN_BLENDER:
                # Disable interface operations for headless
                prefs = bpy.context.preferences
                prefs.view.show_splash = False
                prefs.view.show_tooltips = False
                
                # Make sure we're in object mode
                if bpy.context.active_object and bpy.context.active_object.mode != 'OBJECT':
                    bpy.ops.object.mode_set(mode='OBJECT')
                    
                # Make sure we don't have any active selection
                bpy.ops.object.select_all(action='DESELECT')
                
                # Make sure background mode is active
                bpy.context.window.workspace = bpy.data.workspaces['Scripting']
                
                # Set rendering to use CPU (more reliable in headless)
                if hasattr(bpy.context.preferences.addons['cycles'], 'preferences'):
                    cycles_prefs = bpy.context.preferences.addons['cycles'].preferences
                    cycles_prefs.compute_device_type = 'NONE'
                
                # Set the scene settings for the best headless operation
                scene = bpy.context.scene
                scene.render.engine = 'CYCLES'
                scene.render.use_simplify = True
                
                print("Headless environment configured")
        except Exception as e:
            print(f"Warning: Could not fully configure headless environment: {e}")
            # Continue anyway

    def warning(self, message):
        """Print a warning message"""
        print(f"WARNING: {message}")
        
    def error(self, message):
        """Print an error message"""
        print(f"ERROR: {message}")
        
    def elapsed_time(self):
        """Calculate elapsed time since start"""
        return time.time() - self.smd.startTime if hasattr(self, 'smd') and self.smd else 0
        
    def find_and_apply_textures(self, smd_info):
        """Find and apply textures to materials"""
        print("\n=== FINDING AND APPLYING TEXTURES ===")
        
        # Find all textures in the source directory and nearby
        texture_files = self.find_all_textures(smd_info)
        
        # Match textures to materials based on naming patterns
        self.match_materials_to_textures(texture_files)
        
        # Set up viewport for better texture display
        self.setup_viewport_for_textures()
        
    def find_all_textures(self, smd_info):
        """Find all texture files in the specified paths"""
        # Define search paths
        search_paths = []
        
        # Source directory (where SMD file is)
        if hasattr(smd_info, 'texture_dir') and smd_info.texture_dir:
            source_dir = smd_info.texture_dir
            search_paths.append(source_dir)
            
            # Add common texture subfolders
            search_paths.append(os.path.join(source_dir, "textures"))
            search_paths.append(os.path.join(source_dir, "Textures"))
            search_paths.append(os.path.join(source_dir, "texture"))
            
            # Add parent directory and its texture folders
            parent_dir = os.path.dirname(source_dir)
            if parent_dir and parent_dir != source_dir:
                search_paths.append(parent_dir)
                search_paths.append(os.path.join(parent_dir, "textures"))
                search_paths.append(os.path.join(parent_dir, "Textures"))
        
        # Add blend file directory
        if bpy.data.filepath:
            blend_dir = os.path.dirname(bpy.data.filepath)
            if blend_dir not in search_paths:
                search_paths.append(blend_dir)
                
                # Add texture subfolders
                search_paths.append(os.path.join(blend_dir, "textures"))
                search_paths.append(os.path.join(blend_dir, "Textures"))
        
        # Define recognized image extensions
        image_extensions = {".png", ".jpg", ".jpeg", ".tga", ".bmp", ".tif", ".tiff"}
        
        # Initialize results dictionary (lowercase name to path)
        texture_files = {}
        
        print(f"Searching for textures in {len(search_paths)} locations:")
        for path in search_paths:
            if not os.path.exists(path):
                continue
                
            print(f"  - {path}")
            
            # Search for all image files in this folder
            for ext in image_extensions:
                pattern = os.path.join(path, f"*{ext}")
                for file_path in glob.glob(pattern):
                    filename = os.path.basename(file_path)
                    filename_lower = filename.lower()
                    
                    # Store with lowercase name as key for case-insensitive matching
                    texture_files[filename_lower] = file_path
                    print(f"    ✓ Found texture: {filename}")
                    
            # Also search first-level subfolders
            try:
                for subfolder in os.listdir(path):
                    subfolder_path = os.path.join(path, subfolder)
                    if os.path.isdir(subfolder_path):
                        for ext in image_extensions:
                            pattern = os.path.join(subfolder_path, f"*{ext}")
                            for file_path in glob.glob(pattern):
                                filename = os.path.basename(file_path)
                                filename_lower = filename.lower()
                                
                                # Store with lowercase name as key for case-insensitive matching
                                texture_files[filename_lower] = file_path
                                print(f"    ✓ Found texture in subfolder: {filename}")
            except (PermissionError, OSError) as e:
                print(f"    Warning: Could not scan subfolder in {path}: {e}")
        
        print(f"Found {len(texture_files)} texture files in total")
        return texture_files
        
    def match_materials_to_textures(self, texture_files):
        """Match materials to textures based on naming patterns"""
        if not texture_files:
            print("No textures found to apply to materials")
            return 0
            
        print("\n=== MATCHING MATERIALS TO TEXTURES ===")
        
        # First, load all the textures as Blender images
        loaded_images = {}
        for tex_name, tex_path in texture_files.items():
            try:
                # Check if already loaded
                existing = None
                for img in bpy.data.images:
                    if os.path.basename(img.filepath).lower() == tex_name:
                        existing = img
                        break
                
                if existing:
                    # Update path if needed
                    if existing.filepath != tex_path:
                        existing.filepath = tex_path
                        existing.reload()
                    loaded_images[tex_name] = existing
                else:
                    # Load new image
                    img = bpy.data.images.load(tex_path)
                    loaded_images[tex_name] = img
                    print(f"  ✓ Loaded texture: {tex_name}")
            except Exception as e:
                print(f"  ✗ Failed to load texture {tex_name}: {e}")
        
        if not loaded_images:
            print("No textures could be loaded")
            return 0
            
        # Now connect textures to materials based on name matching
        connections_made = 0
        
        for mat in bpy.data.materials:
            if not mat.use_nodes:
                mat.use_nodes = True
                
            # Skip materials that already have texture nodes
            has_textures = False
            for node in mat.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image:
                    has_textures = True
                    break
                    
            if has_textures:
                print(f"  - Material {mat.name} already has textures")
                continue
                
            # Find matching textures by name
            mat_name_lower = mat.name.lower()
            matched_images = []
            
            # Step 1: Look for direct name matches
            for tex_name, img in loaded_images.items():
                img_name_lower = os.path.splitext(tex_name)[0].lower()
                
                # Direct match or substring match
                if mat_name_lower == img_name_lower or mat_name_lower in img_name_lower or img_name_lower in mat_name_lower:
                    matched_images.append(img)
                    print(f"  ✓ Name match: {mat.name} -> {img.name}")
                    continue
                    
                # Part matching (e.g. material_01 and texture_01)
                mat_parts = mat_name_lower.split('_')
                img_parts = img_name_lower.split('_')
                
                common_parts = [part for part in mat_parts if part in img_parts and len(part) > 1]
                if common_parts:
                    matched_images.append(img)
                    print(f"  ✓ Part match: {mat.name} -> {img.name} (common: {common_parts})")
                    continue
            
            # If we found matches, connect them to the material
            if matched_images:
                for img in matched_images:
                    if self.connect_image_to_material(mat, img):
                        connections_made += 1
        
        # If there are still materials without textures, assign textures from least used
        materials_without_textures = []
        for mat in bpy.data.materials:
            if not mat.use_nodes:
                continue
                
            has_textures = False
            for node in mat.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image:
                    has_textures = True
                    break
                    
            if not has_textures:
                materials_without_textures.append(mat)
        
        if materials_without_textures and loaded_images:
            print(f"\nAssigning textures to {len(materials_without_textures)} materials without textures")
            
            # Sort images by how many materials they're already used in
            images_by_usage = {}
            for img in loaded_images.values():
                usage_count = 0
                for mat in bpy.data.materials:
                    if not mat.use_nodes:
                        continue
                    for node in mat.node_tree.nodes:
                        if node.type == 'TEX_IMAGE' and node.image == img:
                            usage_count += 1
                images_by_usage[img] = usage_count
            
            sorted_images = sorted(loaded_images.values(), key=lambda img: images_by_usage.get(img, 0))
            
            # Assign least-used images first
            for i, mat in enumerate(materials_without_textures):
                if i < len(sorted_images):
                    img = sorted_images[i]
                    if self.connect_image_to_material(mat, img):
                        connections_made += 1
        
        print(f"\nMade {connections_made} new texture connections to materials")
        return connections_made
        
    def connect_image_to_material(self, mat, img):
        """Connect an image to a material as a texture"""
        if not mat.use_nodes:
            mat.use_nodes = True
        
        # Find the Principled BSDF node
        principled = None
        for node in mat.node_tree.nodes:
            if node.type == 'BSDF_PRINCIPLED':
                principled = node
                break
        
        # Create one if it doesn't exist
        if not principled:
            principled = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
            
            # Try to connect to an output node
            output = None
            for node in mat.node_tree.nodes:
                if node.type == 'OUTPUT_MATERIAL':
                    output = node
                    break
                    
            if output:
                mat.node_tree.links.new(principled.outputs[0], output.inputs[0])
        
        # Check if the image is already connected to this material
        for node in mat.node_tree.nodes:
            if node.type == 'TEX_IMAGE' and node.image == img:
                print(f"  - Image {img.name} already connected to {mat.name}")
                return False
        
        # Create texture node
        tex_node = mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex_node.image = img
        tex_node.location.x = principled.location.x - 300
        tex_node.location.y = principled.location.y
        
        # Determine texture type based on name
        img_name_lower = img.name.lower()
        
        # Check for specific texture types
        is_normal = any(x in img_name_lower for x in ['normal', 'norm', 'nrm', '_n'])
        is_roughness = any(x in img_name_lower for x in ['rough', 'rgh', '_r'])
        is_metallic = any(x in img_name_lower for x in ['metal', 'mtl', '_m'])
        is_specular = any(x in img_name_lower for x in ['spec', 'spc', '_s'])
        is_diffuse = any(x in img_name_lower for x in ['diff', 'albedo', 'col', 'color', '_d', '_c'])
        
        # Connect based on detected type
        if is_normal:
            # Add normal map node
            normal_map = mat.node_tree.nodes.new('ShaderNodeNormalMap')
            normal_map.location = (principled.location.x - 150, principled.location.y - 150)
            
            # Set non-color data
            img.colorspace_settings.name = 'Non-Color'
            
            # Connect texture to normal map
            mat.node_tree.links.new(tex_node.outputs['Color'], normal_map.inputs['Color'])
            
            # Connect normal map to principled
            mat.node_tree.links.new(normal_map.outputs['Normal'], principled.inputs['Normal'])
            
            print(f"  ✓ Connected {img.name} as normal map to {mat.name}")
                
        elif is_roughness:
            # Use non-color data
            img.colorspace_settings.name = 'Non-Color'
            mat.node_tree.links.new(tex_node.outputs['Color'], principled.inputs['Roughness'])
            
            print(f"  ✓ Connected {img.name} as roughness to {mat.name}")
                
        elif is_metallic:
            # Use non-color data
            img.colorspace_settings.name = 'Non-Color'
            mat.node_tree.links.new(tex_node.outputs['Color'], principled.inputs['Metallic'])
            
            print(f"  ✓ Connected {img.name} as metallic to {mat.name}")
                
        elif is_specular:
            # Use non-color data
            img.colorspace_settings.name = 'Non-Color'
            mat.node_tree.links.new(tex_node.outputs['Color'], principled.inputs['Specular'])
            
            print(f"  ✓ Connected {img.name} as specular to {mat.name}")
                
        else:
            # Default to base color
            mat.node_tree.links.new(tex_node.outputs['Color'], principled.inputs['Base Color'])
            
            print(f"  ✓ Connected {img.name} as base color to {mat.name}")
        
        return True

    def setup_viewport_for_textures(self):
        """Configure viewport settings for optimal texture display"""
        print("\n=== CONFIGURING VIEWPORT FOR TEXTURES ===")
        
        # Set material preview mode for better viewport display
        for mat in bpy.data.materials:
            if hasattr(mat, 'preview_render_type'):
                mat.preview_render_type = 'FLAT'
        
        # Enable texture display in the viewport
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        # Set shading type to MATERIAL
                        space.shading.type = 'MATERIAL'
                        
                        # Enable texture display
                        space.shading.use_scene_lights = True
                        space.shading.use_scene_world = False
                        space.shading.light = 'STUDIO'
                        
                        print("✓ Viewport configured for texture display")
                        break
        
        print("✓ All materials configured for texture display")


def main():
    # Blender adds its own arguments, we need to check for -- separator
    argv = sys.argv
    
    if "--" in argv:
        # Get arguments after --
        argv = argv[argv.index("--") + 1:]
    else:
        # If the script is run directly without --, use all args
        # But skip the first one which is the script name when running outside Blender
        if not argv[0].endswith('blender') and not argv[0].endswith('blender.exe'):
            argv = argv[1:]
    
    # Check if we're in Blender
    if not IN_BLENDER:
        print("Error: This script must be run with Blender's Python interpreter.")
        print("Use: blender --background --python smd_to_blend_cli.py -- input.smd output.blend")
        return 1
    
    # Simple argument parsing without argparse to handle basic patterns
    if len(argv) < 1:
        print("Error: Input file is required")
        print("Usage: blender --background --python smd_to_blend_cli.py -- input.smd [output.blend]")
        return 1
        
    input_path = argv[0]
    
    # Handle output path
    if len(argv) > 1:
        # Check if second argument is a direct output path or if it's -o flag
        if argv[1] == "-o" or argv[1] == "--output":
            if len(argv) > 2:
                output_path = argv[2]
            else:
                # Default if -o provided but no path followed
                output_path = Path(input_path).with_suffix('.blend')
        else:
            output_path = argv[1]
    else:
        # Default output name if none provided
        output_path = Path(input_path).with_suffix('.blend')
    
    # Validate input file
    input_path = Path(input_path)
    if not input_path.exists():
        print(f"Error: Input file '{input_path}' not found")
        return 1
    
    if not input_path.suffix.lower() == '.smd':
        print(f"Error: Input file must be a .smd file")
        return 1
    
    # Output path should be a Path object
    output_path = Path(output_path)
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Convert
    converter = SMDToBlendCLI()
    success = converter.convert_smd_to_blend(str(input_path), str(output_path))
    
    if success:
        print(f"\nConversion completed successfully!")
        print(f"Input:  {input_path}")
        print(f"Output: {output_path}")
        return 0
    else:
        print(f"\nConversion failed!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
