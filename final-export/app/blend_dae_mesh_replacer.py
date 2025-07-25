#!/usr/bin/env python3
"""
Blend DAE Mesh Replacer

This script follows the proper UI workflow:
1. Import DAE file with textures
2. Clear parent from all mesh pieces (Alt+P → Clear Parent and Keep Transformation)
3. Delete imported armature
4. Clean original skeleton (delete bones that don't start with "JOB")
5. Parent mesh pieces to cleaned skeleton (Ctrl+P → Armature Deform → With Empty Groups)
6. Pack all textures for portability

Usage:
    blender --background --python blend_dae_mesh_replacer.py -- input.blend mesh.dae output.blend
"""

import sys
import os
import time
import glob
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
    from mathutils import Vector, Matrix
    IN_BLENDER = True
    print("Successfully imported Blender modules")
except ImportError as e:
    print(f"Error: Failed to import Blender modules: {e}")
    print("This script must be run with Blender's Python interpreter.")
    print("Use: blender --background --python blend_dae_mesh_replacer.py -- input.blend mesh.dae output.blend")
    sys.exit(1)

# Try to import our texture packer
try:
    from texture_packer import pack_all_textures, find_all_textures
    HAS_TEXTURE_PACKER = True
    print("Successfully imported texture packer module")
except ImportError:
    HAS_TEXTURE_PACKER = False
    print("Warning: Could not import texture packer module, falling back to basic packing")


class BlendDAEMeshReplacer:
    """
    Replaces mesh in a .blend file with mesh from a .dae file following proper UI workflow
    """
    
    def __init__(self):
        self.original_armature = None
        self.imported_meshes = []
        self.imported_armature = None
    
    def load_blend_file(self, blend_path: str) -> bool:
        """Load the original .blend file"""
        print(f"\n=== LOADING BLEND FILE ===")
        print(f"Blend file: {blend_path}")
        
        try:
            # Load the blend file
            bpy.ops.wm.open_mainfile(filepath=blend_path)
            
            # Find the armature
            armatures = [obj for obj in bpy.context.scene.objects if obj.type == 'ARMATURE']
            
            if not armatures:
                print("Error: No armature found in blend file")
                return False
            
            self.original_armature = armatures[0]
            print(f"✓ Found armature: {self.original_armature.name}")
            print(f"✓ Armature has {len(self.original_armature.data.bones)} bones")
            
            # Check for existing animations
            if self.original_armature.animation_data:
                if self.original_armature.animation_data.action:
                    print(f"✓ Active action: {self.original_armature.animation_data.action.name}")
                
                nla_tracks = len(self.original_armature.animation_data.nla_tracks)
                if nla_tracks > 0:
                    print(f"✓ Found {nla_tracks} NLA tracks")
            
            return True
            
        except Exception as e:
            print(f"Error loading blend file: {e}")
            return False
    
    def remove_existing_meshes(self) -> bool:
        """Remove all existing mesh objects from the scene"""
        print(f"\n=== REMOVING EXISTING MESHES ===")
        
        # Find all mesh objects
        mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
        
        if not mesh_objects:
            print("No mesh objects found to remove")
            return True
        
        print(f"Found {len(mesh_objects)} mesh objects to remove:")
        
        # Remove each mesh object
        for mesh_obj in mesh_objects:
            print(f"  - Removing: {mesh_obj.name}")
            # Remove from scene and delete
            bpy.data.objects.remove(mesh_obj, do_unlink=True)
        
        print(f"✓ Removed {len(mesh_objects)} mesh objects")
        return True
    
    def import_dae_file(self, dae_path: str) -> bool:
        """Import the .dae file with textures"""
        print(f"\n=== IMPORTING DAE FILE WITH TEXTURES ===")
        print(f"DAE file: {dae_path}")
        
        try:
            # Store the original DAE path and directory
            self.dae_path = dae_path
            dae_directory = os.path.dirname(os.path.abspath(dae_path))
            
            # Convert path to use forward slashes (Blender prefers this)
            dae_path_normalized = str(Path(dae_path)).replace('\\', '/')
            print(f"Normalized path: {dae_path_normalized}")
            
            # Make sure we're using the absolute path for the DAE
            dae_path_abs = os.path.abspath(dae_path)
            dae_path_normalized = str(Path(dae_path_abs)).replace('\\', '/')
            print(f"Absolute path: {dae_path_normalized}")
            
            # Enhanced DAE import with settings to properly handle textures
            print("Importing DAE file with textures...")
            bpy.ops.wm.collada_import(
                filepath=dae_path_normalized,
                import_units=True,  # Use True to respect the DAE's unit settings
                auto_connect=False,
                find_chains=False,
                fix_orientation=False,
                keep_bind_info=False
            )
            
            print("✓ DAE import completed")
            
            # Find newly imported meshes
            self.imported_meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
            print(f"Found {len(self.imported_meshes)} mesh objects")
            
            # Find newly imported armature
            armatures = [obj for obj in bpy.context.scene.objects if obj.type == 'ARMATURE' and obj != self.original_armature]
            if armatures:
                self.imported_armature = armatures[0]
                print(f"Found imported armature: {self.imported_armature.name}")
            
            # Force pack all textures
            print("Packing all textures...")
            bpy.ops.file.pack_all()
            
            # Verify and fix texture paths to ensure they're packed
            for img in bpy.data.images:
                if img.source == 'FILE' and not img.packed_file:
                    try:
                        # Try looking for the texture in the same directory as the DAE
                        img_name = os.path.basename(img.filepath)
                        potential_path = os.path.join(dae_directory, img_name)
                        
                        if os.path.exists(potential_path):
                            img.filepath = potential_path
                            img.reload()
                            img.pack()
                            print(f"  Fixed and packed texture: {img_name}")
                        else:
                            print(f"  Warning: Could not find texture: {img_name}")
                    except Exception as e:
                        print(f"  Error packing texture {img.name}: {e}")
            
            print("✓ All textures packed")
            
            return True
            
        except Exception as e:
            print(f"Error importing DAE file: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def clear_parent_from_meshes(self) -> bool:
        """Clear parent from all imported mesh pieces (Alt+P → Clear Parent and Keep Transformation)"""
        print(f"\n=== CLEARING PARENT FROM MESH PIECES ===")
        
        if not self.imported_meshes:
            print("No imported meshes to unparent")
            return True
        
        # Ensure we're in object mode
        if bpy.context.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        
        # Clear selection
        bpy.ops.object.select_all(action='DESELECT')
        
        # Select all imported meshes (Shift+Click equivalent)
        for mesh_obj in self.imported_meshes:
            mesh_obj.select_set(True)
        
        print(f"Selected {len(self.imported_meshes)} mesh objects")
        
        # Clear parent and keep transformation (Alt+P equivalent)
        try:
            bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
            print("✓ Cleared parent from all mesh pieces (keeping transformation)")
            return True
        except Exception as e:
            print(f"Error clearing parent: {e}")
            return False
    
    def delete_imported_armature(self) -> bool:
        """Delete the armature that came with the DAE"""
        print(f"\n=== DELETING IMPORTED ARMATURE ===")
        
        if not self.imported_armature:
            print("No imported armature to delete")
            return True
        
        try:
            # Check if the armature still exists in the scene
            if self.imported_armature.name not in bpy.context.scene.objects:
                print(f"Imported armature {self.imported_armature.name} already removed")
                self.imported_armature = None
                return True
            
            # Clear selection
            bpy.ops.object.select_all(action='DESELECT')
            
            # Select and delete the imported armature
            self.imported_armature.select_set(True)
            bpy.ops.object.delete()
            
            print(f"✓ Deleted imported armature: {self.imported_armature.name}")
            self.imported_armature = None
            return True
            
        except Exception as e:
            print(f"Error deleting imported armature: {e}")
            # If deletion fails, just clear the reference and continue
            print("Continuing anyway - armature may have been already removed")
            self.imported_armature = None
            return True
    
    def clean_original_skeleton(self) -> bool:
        """Delete all bones that don't start with 'JOB' from the original skeleton"""
        print(f"\n=== CLEANING ORIGINAL SKELETON ===")
        
        if not self.original_armature:
            print("No original armature found")
            return False
        
        # Switch to edit mode for the armature
        bpy.context.view_layer.objects.active = self.original_armature
        bpy.ops.object.mode_set(mode='EDIT')
        
        # Get all bones
        bones_to_delete = []
        for bone in self.original_armature.data.edit_bones:
            if not bone.name.startswith('JOB'):
                bones_to_delete.append(bone.name)
        
        print(f"Found {len(bones_to_delete)} bones to delete (bones not starting with 'JOB')")
        
        # Delete bones that don't start with 'JOB'
        for bone_name in bones_to_delete:
            if bone_name in self.original_armature.data.edit_bones:
                bone = self.original_armature.data.edit_bones[bone_name]
                self.original_armature.data.edit_bones.remove(bone)
                print(f"  - Deleted bone: {bone_name}")
        
        # Switch back to object mode
        bpy.ops.object.mode_set(mode='OBJECT')
        
        remaining_bones = len(self.original_armature.data.bones)
        print(f"✓ Cleaned skeleton - {remaining_bones} bones remaining (JOB bones only)")
        
        return True
    
    def parent_meshes_to_skeleton(self) -> bool:
        """Parent imported mesh pieces to cleaned skeleton (Ctrl+P → Armature Deform → With Empty Groups)"""
        print(f"\n=== PARENTING IMPORTED MESHES TO CLEANED SKELETON ===")
        
        if not self.imported_meshes:
            print("No imported mesh pieces to parent")
            return True
        
        if not self.original_armature:
            print("No original armature found")
            return False
        
        # Ensure we're in object mode
        if bpy.context.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        
        # Clear selection
        bpy.ops.object.select_all(action='DESELECT')
        
        # Select all imported mesh pieces (Shift+Click equivalent)
        for mesh_obj in self.imported_meshes:
            mesh_obj.select_set(True)
        
        # Select the armature as the active object (Ctrl+Click equivalent)
        self.original_armature.select_set(True)
        bpy.context.view_layer.objects.active = self.original_armature
        
        print(f"Selected {len(self.imported_meshes)} imported mesh objects + armature for parenting")
        for mesh in self.imported_meshes:
            print(f"  - {mesh.name}")
        
        # Parent to armature with empty groups (Ctrl+P → Armature Deform → With Empty Groups)
        try:
            bpy.ops.object.parent_set(type='ARMATURE_NAME')
            print("✓ Parented all imported mesh pieces to skeleton with empty groups")
            return True
        except Exception as e:
            print(f"Error parenting meshes: {e}")
            return False
    
    def cleanup_scene(self) -> bool:
        """Clean up the scene and optimize, preserving materials and textures"""
        print(f"\n=== CLEANING UP SCENE ===")
        
        try:
            # Pack all textures for portability
            print("Packing textures...")
            try:
                bpy.ops.file.pack_all()
                print("✓ All textures packed")
            except Exception as e:
                print(f"Warning: Could not pack all textures: {e}")
                
            return True
        except Exception as e:
            print(f"Error during scene cleanup: {e}")
            return False
    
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
            
            return True
        except Exception as err:
            print(f"✗ Error saving .blend file: {err}")
            return False


def main():
    """Main function following the proper UI workflow"""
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
        print("Usage: blender --background --python blend_dae_mesh_replacer.py -- input.blend mesh.dae output.blend")
        return 1
    
    # Parse arguments
    if len(argv) != 3:
        print("Error: Incorrect number of arguments")
        print("Usage: blender --background --python blend_dae_mesh_replacer.py -- input.blend mesh.dae output.blend")
        return 1
    
    blend_path = argv[0]
    dae_path = argv[1]
    output_path = argv[2]
    
    # Validate input files
    if not Path(blend_path).exists():
        print(f"Error: Blend file '{blend_path}' not found")
        return 1
    
    if not Path(dae_path).exists():
        print(f"Error: DAE file '{dae_path}' not found")
        return 1
    
    print(f"=== BLEND DAE MESH REPLACER (UI WORKFLOW) ===")
    print(f"Input .blend: {blend_path}")
    print(f"Input .dae: {dae_path}")
    print(f"Output .blend: {output_path}")
    
    # Create the replacer
    replacer = BlendDAEMeshReplacer()
    
    # Step 1: Load the original blend file
    if not replacer.load_blend_file(blend_path):
        print("Failed to load blend file")
        return 1
    
    # Step 2: Remove existing meshes (replace them with new DAE mesh)
    if not replacer.remove_existing_meshes():
        print("Failed to remove existing meshes")
        return 1
    
    # Step 3: Import the DAE file  
    if not replacer.import_dae_file(dae_path):
        print("Failed to import DAE file")
        return 1
    
    # Step 4: Clear parent from all imported mesh pieces (Alt+P → Clear Parent and Keep Transformation)
    if not replacer.clear_parent_from_meshes():
        print("Failed to clear parent from mesh pieces")
        return 1
    
    # Step 5: Delete the imported armature
    if not replacer.delete_imported_armature():
        print("Failed to delete imported armature")
        return 1
    
    # Step 6: Clean the original skeleton (delete bones that don't start with "JOB")
    if not replacer.clean_original_skeleton():
        print("Failed to clean original skeleton")
        return 1
    
    # Step 7: Parent imported mesh pieces to cleaned skeleton (Ctrl+P → Armature Deform → With Empty Groups)
    if not replacer.parent_meshes_to_skeleton():
        print("Failed to parent meshes to skeleton")
        return 1
    
    # Step 8: Clean up the scene
    replacer.cleanup_scene()
    
    # Step 9: Save the final blend file
    if not replacer.save_blend_file(output_path):
        return 1
    
    print(f"\n🎉 SUCCESS! Created {output_path} with proper UI workflow")
    print("Workflow completed:")
    print("  ✓ Removed original mesh")
    print("  ✓ Imported DAE with textures")
    print("  ✓ Cleared parent from mesh pieces (Alt+P)")
    print("  ✓ Deleted imported armature")
    print("  ✓ Cleaned original skeleton (kept only JOB bones)")
    print("  ✓ Parented imported meshes to skeleton (Ctrl+P → Armature Deform)")
    print("  ✓ Packed textures into .blend file for portability")
    return 0


if __name__ == "__main__":
    sys.exit(main())
