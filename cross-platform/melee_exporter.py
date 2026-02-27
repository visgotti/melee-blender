#!/usr/bin/env python3
"""
Melee Blender Export Tool - Cross-Platform Pipeline

A platform-agnostic Python tool for extracting character models and animations
from Super Smash Bros. Melee ISO files and exporting them as GLB files for Godot.

This replaces the Windows-only batch file pipeline with a clean Python implementation
that works on macOS, Linux, and Windows.

Usage:
    python melee_exporter.py /path/to/melee.iso
    python melee_exporter.py /path/to/melee.iso --character Mario
    python melee_exporter.py /path/to/melee.iso --skip-animations
    python melee_exporter.py /path/to/melee.iso --blend-only

Requirements:
    - Python 3.8+
    - Blender 4.0+ (must be in PATH or set BLENDER_PATH environment variable)
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

# Import our modules - use 1:1 ported version
from iso_extractor import ISOExtractor
try:
    from hsd_exporter_11 import HSDExporter  # 1:1 ported version
except ImportError:
    from hsd_exporter import HSDExporter  # Fallback

# ANSI colors for terminal output
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def color_print(msg: str, color: str = Colors.ENDC):
    """Print colored message (works on most terminals)"""
    if sys.stdout.isatty():
        print(f"{color}{msg}{Colors.ENDC}")
    else:
        print(msg)


class MeleeExporter:
    """
    Main pipeline controller for the Melee export process.
    
    Pipeline stages:
    1. ISO Export - Extract .dat files from the Melee ISO
    2. HSD Export - Convert .dat files to .smd/.dae models and .anim animations
    3. Final Export - Combine models and animations into .blend/.glb files
    """
    
    def __init__(self, script_dir: Path):
        self.script_dir = script_dir
        self.project_root = script_dir.parent
        
        # Set up paths
        self.iso_export_dir = self.project_root / "iso-export" / "exported"
        self.hsd_export_dir = self.project_root / "hsd-export" / "exported"
        self.final_export_dir = self.project_root / "final-export" / "exported"
        
        # Load character mappings
        self.mappings_file = self.project_root / "dat_file_mappings.json"
        self.character_mappings = self._load_mappings()
        
        # Find Blender
        self.blender_path = self._find_blender()
        
    def _load_mappings(self) -> List[Dict]:
        """Load the character DAT file mappings"""
        if not self.mappings_file.exists():
            color_print(f"Error: Character mappings file not found: {self.mappings_file}", Colors.FAIL)
            return []
        
        with open(self.mappings_file, 'r') as f:
            return json.load(f)
    
    def _find_blender(self) -> Optional[str]:
        """Find the Blender executable"""
        # Check environment variable first
        blender_env = os.environ.get('BLENDER_PATH')
        if blender_env and os.path.exists(blender_env):
            return blender_env
        
        system = platform.system()
        
        if system == "Darwin":  # macOS
            # Common Blender paths on macOS
            mac_paths = [
                "/Applications/Blender.app/Contents/MacOS/Blender",
                "/Applications/Blender.app/Contents/MacOS/blender",
                os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender"),
            ]
            # Also check for version-specific installations
            for version in ["4.2", "4.1", "4.0", "3.6"]:
                mac_paths.append(f"/Applications/Blender {version}.app/Contents/MacOS/Blender")
            
            for path in mac_paths:
                if os.path.exists(path):
                    return path
                    
        elif system == "Windows":
            # Common Blender paths on Windows
            win_paths = [
                r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
                r"C:\Program Files\Blender Foundation\Blender 4.1\blender.exe",
                r"C:\Program Files\Blender Foundation\Blender 4.0\blender.exe",
                r"C:\Program Files\Blender Foundation\Blender 3.6\blender.exe",
                r"C:\Program Files\Blender Foundation\Blender\blender.exe",
            ]
            for path in win_paths:
                if os.path.exists(path):
                    return path
                    
        elif system == "Linux":
            # Common Blender paths on Linux
            linux_paths = [
                "/usr/bin/blender",
                "/snap/bin/blender",
                "/usr/local/bin/blender",
                os.path.expanduser("~/.local/bin/blender"),
            ]
            for path in linux_paths:
                if os.path.exists(path):
                    return path
        
        # Try PATH
        blender_in_path = shutil.which("blender")
        if blender_in_path:
            return blender_in_path
            
        return None
    
    def get_character_list(self) -> List[str]:
        """Get list of all character names"""
        return [char["character"] for char in self.character_mappings]
    
    def get_character_info(self, character_name: str) -> Optional[Dict]:
        """Get character info by name (case-insensitive)"""
        for char in self.character_mappings:
            if char["character"].lower() == character_name.lower():
                return char
        return None
    
    def run_pipeline(
        self,
        iso_path: str,
        skip_animations: bool = False,
        skip_models: bool = False,
        only_character: Optional[str] = None,
        blend_only: bool = False,
        no_blender: bool = False,
        force_extract: bool = False
    ) -> bool:
        """
        Run the complete export pipeline.
        
        Args:
            iso_path: Path to the Melee ISO file
            skip_animations: Skip animation extraction
            skip_models: Skip model extraction
            only_character: Only process this character
            blend_only: Only output .blend files, skip GLB export
            no_blender: Use pure Python GLB export (no Blender required)
            force_extract: Force re-extraction even if files exist
        
        Returns:
            True if successful, False otherwise
        """
        iso_path = Path(iso_path)
        
        # Validate inputs
        if not iso_path.exists():
            color_print(f"Error: ISO file not found: {iso_path}", Colors.FAIL)
            return False
        
        if iso_path.suffix.lower() != ".iso":
            color_print(f"Error: File is not an ISO: {iso_path}", Colors.FAIL)
            return False
        
        if not no_blender and not self.blender_path:
            color_print("Error: Blender not found! Please install Blender, set BLENDER_PATH, or use --no-blender.", Colors.FAIL)
            return False
        
        color_print(f"\n{'='*60}", Colors.HEADER)
        color_print("MELEE BLENDER EXPORT TOOL - Cross-Platform", Colors.HEADER)
        color_print(f"{'='*60}\n", Colors.HEADER)
        
        color_print(f"ISO Path: {iso_path}", Colors.CYAN)
        if no_blender:
            color_print("Export Mode: Pure Python (no Blender)", Colors.CYAN)
        else:
            color_print(f"Blender: {self.blender_path}", Colors.CYAN)
        color_print(f"Platform: {platform.system()} {platform.machine()}", Colors.CYAN)
        
        if only_character:
            char_info = self.get_character_info(only_character)
            if not char_info:
                color_print(f"Error: Character '{only_character}' not found!", Colors.FAIL)
                color_print(f"Available characters: {', '.join(self.get_character_list())}", Colors.WARNING)
                return False
            color_print(f"Character: {only_character}", Colors.CYAN)
        
        print()
        
        # Determine which characters to process (matches batch logic)
        if only_character:
            characters_to_process = [self.get_character_info(only_character)]
        else:
            characters_to_process = self.character_mappings
        
        # Stage 1: Extract ISO (matches batch skip logic)
        if not self._should_skip_iso_export(force_extract):
            color_print("\n=== STAGE 1: ISO EXTRACTION ===", Colors.BLUE)
            if not self._run_iso_export(iso_path):
                return False
        else:
            color_print("\n=== STAGE 1: ISO EXTRACTION (SKIPPED - files exist) ===", Colors.GREEN)

        # Stage 2: HSD Export (models first, then animations)
        color_print("\n=== STAGE 2: HSD EXPORT ===", Colors.BLUE)
        if not skip_models:
            color_print("\n--- Exporting all character models ---", Colors.CYAN)
            for char_info in characters_to_process:
                char_name = char_info["character"]
                color_print(f"\nExporting model: {char_name}", Colors.CYAN)
                if not self._run_hsd_model_export(char_info):
                    color_print(f"Warning: Failed to export model for {char_name}", Colors.WARNING)

        if not skip_animations:
            color_print("\n--- Exporting all character animations ---", Colors.CYAN)
            for char_info in characters_to_process:
                char_name = char_info["character"]
                color_print(f"\nExporting animations: {char_name}", Colors.CYAN)
                if not self._run_hsd_animation_export(char_info):
                    color_print(f"Warning: Failed to export animations for {char_name}", Colors.WARNING)

        # Stage 3: Final Export (matches batch; always uses Blender unless no_blender requested)
        if no_blender:
            color_print("\n=== STAGE 3: PURE PYTHON GLB EXPORT ===", Colors.BLUE)
        else:
            color_print("\n=== STAGE 3: FINAL EXPORT ===", Colors.BLUE)

        for char_info in characters_to_process:
            char_name = char_info["character"]
            color_print(f"\n--- Final export: {char_name} ---", Colors.CYAN)
            if no_blender:
                if not self._run_pure_python_export(char_name):
                    color_print(f"Warning: Failed pure Python export for {char_name}", Colors.WARNING)
            else:
                if not self._run_final_export(char_name, blend_only, skip_models, skip_animations):
                    color_print(f"Warning: Failed final export for {char_name}", Colors.WARNING)
        
        # Done!
        color_print(f"\n{'='*60}", Colors.GREEN)
        color_print("EXPORT COMPLETE!", Colors.GREEN)
        color_print(f"{'='*60}\n", Colors.GREEN)
        color_print(f"Output directory: {self.final_export_dir}", Colors.CYAN)
        
        return True
    
    def _should_skip_iso_export(self, force: bool) -> bool:
        """Check if we should skip ISO export (files already exist)"""
        if force:
            return False
        
        if not self.iso_export_dir.exists():
            return False
        
        # Count existing files (matches batch logic)
        try:
            file_count = len([f for f in self.iso_export_dir.iterdir()])
        except Exception:
            file_count = 0
        return file_count > 1000  # Melee has ~1600 files
    
    def _run_iso_export(self, iso_path: Path) -> bool:
        """Run the ISO extraction stage"""
        color_print(f"Extracting ISO to: {self.iso_export_dir}", Colors.CYAN)
        
        # Create output directory
        self.iso_export_dir.mkdir(parents=True, exist_ok=True)
        
        # Use our Python ISO extractor
        try:
            extractor = ISOExtractor()
            return extractor.extract_iso(str(iso_path), str(self.iso_export_dir))
        except Exception as e:
            color_print(f"Error during ISO extraction: {e}", Colors.FAIL)
            return False
    
    def _run_hsd_model_export(self, char_info: Dict) -> bool:
        """Run the HSD model export for a character"""
        char_name = char_info["character"]
        base_outfit = char_info.get("baseOutfit", char_info.get("baseFile"))
        
        if not base_outfit:
            color_print(f"No base outfit file for {char_name}", Colors.WARNING)
            return False
        
        dat_path = self.iso_export_dir / base_outfit
        if not dat_path.exists():
            color_print(f"DAT file not found: {dat_path}", Colors.WARNING)
            return False
        
        output_dir = self.hsd_export_dir / char_name / "models"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            exporter = HSDExporter()
            return exporter.export_model(str(dat_path), char_name, str(output_dir))
        except Exception as e:
            color_print(f"Error during model export: {e}", Colors.FAIL)
            return False
    
    def _run_hsd_animation_export(self, char_info: Dict) -> bool:
        """Run the HSD animation export for a character"""
        char_name = char_info["character"]
        base_file = char_info.get("baseFile")
        anim_file = char_info.get("animationFile")
        
        if not base_file or not anim_file:
            color_print(f"Missing animation files for {char_name}", Colors.WARNING)
            return False
        
        base_path = self.iso_export_dir / base_file
        anim_path = self.iso_export_dir / anim_file
        
        if not base_path.exists():
            color_print(f"Base file not found: {base_path}", Colors.WARNING)
            return False
        
        if not anim_path.exists():
            color_print(f"Animation file not found: {anim_path}", Colors.WARNING)
            return False
        
        output_dir = self.hsd_export_dir / char_name / "animations"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            exporter = HSDExporter()
            return exporter.export_animations(str(base_path), str(anim_path), str(output_dir))
        except Exception as e:
            color_print(f"Error during animation export: {e}", Colors.FAIL)
            return False
    
    def _run_pure_python_export(self, char_name: str) -> bool:
        """
        Run pure Python GLB export for a character.
        The GLB is now generated directly by HSD exporter, so just copy it to final output.
        """
        # GLB is now generated by HSD exporter directly
        glb_source = self.hsd_export_dir / char_name / "models" / f"{char_name}.glb"
        glb_output = self.final_export_dir / f"{char_name}.glb"
        
        # Ensure output directory exists
        self.final_export_dir.mkdir(parents=True, exist_ok=True)
        
        if not glb_source.exists():
            color_print(f"GLB file not found: {glb_source}", Colors.WARNING)
            return False
        
        try:
            import shutil
            shutil.copy2(glb_source, glb_output)
            
            if glb_output.exists():
                file_size = glb_output.stat().st_size
                color_print(f"✓ Exported: {glb_output.name} ({file_size} bytes)", Colors.GREEN)
                return True
            else:
                color_print(f"GLB copy failed", Colors.WARNING)
                return False
                
        except Exception as e:
            color_print(f"Error during export: {e}", Colors.FAIL)
            import traceback
            traceback.print_exc()
            return False
    
    def _parse_dae_to_scene(self, dae_path: str, scene_name: str):
        """Parse a COLLADA DAE file into an IOScene"""
        from ionet_11 import (
            IOScene, IOModel, IOMesh, IOVertex, IOPolygon, IOBone,
            IOBoneWeight, IOSkeleton, IOPrimitive, Vector3
        )
        import xml.etree.ElementTree as ET
        
        try:
            tree = ET.parse(dae_path)
            root = tree.getroot()
            
            # COLLADA namespace
            ns = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
            
            scene = IOScene()
            scene.name = scene_name
            
            model = IOModel()
            model.name = scene_name
            scene.models.append(model)
            
            # Parse skeleton from library_visual_scenes
            skeleton = IOSkeleton()
            visual_scene = root.find('.//c:library_visual_scenes/c:visual_scene', ns)
            if visual_scene is not None:
                # Find all joint nodes
                for node in visual_scene.findall('.//c:node[@type="JOINT"]', ns):
                    bone = self._parse_dae_joint(node, ns)
                    if bone and bone.parent is None:
                        skeleton.root_bones.append(bone)
            
            # If no joints found, create a placeholder root
            if not skeleton.root_bones:
                root_bone = IOBone()
                root_bone.name = "root"
                root_bone.translation = Vector3(0, 0, 0)
                root_bone.rotation_euler = Vector3(0, 0, 0)
                root_bone.scale = Vector3(1, 1, 1)
                skeleton.root_bones.append(root_bone)
            
            model.skeleton = skeleton
            
            # Parse geometry from library_geometries
            geometries = root.find('.//c:library_geometries', ns)
            if geometries is not None:
                for geom in geometries.findall('c:geometry', ns):
                    mesh_elem = geom.find('c:mesh', ns)
                    if mesh_elem is not None:
                        io_mesh = self._parse_dae_mesh(mesh_elem, ns, geom.get('name', 'mesh'))
                        if io_mesh:
                            model.meshes.append(io_mesh)
            
            return scene
            
        except Exception as e:
            color_print(f"Error parsing DAE: {e}", Colors.WARNING)
            import traceback
            traceback.print_exc()
            return None
    
    def _parse_dae_joint(self, node, ns):
        """Parse a COLLADA joint node into IOBone"""
        from ionet_11 import IOBone, Vector3
        import re
        
        bone = IOBone()
        bone.name = node.get('name', node.get('id', 'bone'))
        
        # Parse matrix transform
        matrix_elem = node.find('c:matrix', ns)
        if matrix_elem is not None:
            values = [float(v) for v in matrix_elem.text.split()]
            if len(values) == 16:
                # Extract translation from matrix
                bone.translation = Vector3(values[3], values[7], values[11])
                bone.rotation_euler = Vector3(0, 0, 0)  # Would need proper decomposition
                bone.scale = Vector3(1, 1, 1)
        else:
            bone.translation = Vector3(0, 0, 0)
            bone.rotation_euler = Vector3(0, 0, 0)
            bone.scale = Vector3(1, 1, 1)
        
        # Parse child joints
        for child_node in node.findall('c:node[@type="JOINT"]', ns):
            child_bone = self._parse_dae_joint(child_node, ns)
            if child_bone:
                bone.add_child(child_bone)
        
        return bone
    
    def _parse_dae_mesh(self, mesh_elem, ns, mesh_name: str):
        """Parse a COLLADA mesh element into IOMesh"""
        from ionet_11 import IOMesh, IOVertex, IOPolygon, IOPrimitive, Vector3
        
        io_mesh = IOMesh()
        io_mesh.name = mesh_name
        
        # Build source data lookup
        sources = {}
        for source in mesh_elem.findall('c:source', ns):
            source_id = source.get('id')
            float_array = source.find('c:float_array', ns)
            if float_array is not None:
                values = [float(v) for v in float_array.text.split()]
                sources[source_id] = values
        
        # Parse vertices
        vertices_elem = mesh_elem.find('c:vertices', ns)
        position_source_id = None
        if vertices_elem is not None:
            pos_input = vertices_elem.find('c:input[@semantic="POSITION"]', ns)
            if pos_input is not None:
                position_source_id = pos_input.get('source', '').lstrip('#')
        
        # Parse triangles
        for triangles in mesh_elem.findall('c:triangles', ns):
            p_elem = triangles.find('c:p', ns)
            if p_elem is None:
                continue
            
            indices = [int(i) for i in p_elem.text.split()]
            
            # Count inputs (stride)
            inputs = triangles.findall('c:input', ns)
            stride = len(inputs)
            
            # Find semantic offsets
            pos_offset = 0
            normal_offset = -1
            
            for inp in inputs:
                semantic = inp.get('semantic')
                offset = int(inp.get('offset', 0))
                if semantic == 'VERTEX':
                    pos_offset = offset
                elif semantic == 'NORMAL':
                    normal_offset = offset
            
            # Get position data
            positions = sources.get(position_source_id, [])
            
            # Build vertices
            polygon = IOPolygon()
            polygon.primitive_type = IOPrimitive.TRIANGLE
            
            num_tris = len(indices) // (stride * 3)
            for tri in range(num_tris):
                for vert in range(3):
                    idx_base = (tri * 3 + vert) * stride
                    pos_idx = indices[idx_base + pos_offset]
                    
                    v = IOVertex()
                    if pos_idx * 3 + 2 < len(positions):
                        v.position = Vector3(
                            positions[pos_idx * 3],
                            positions[pos_idx * 3 + 1],
                            positions[pos_idx * 3 + 2]
                        )
                    else:
                        v.position = Vector3(0, 0, 0)
                    
                    v.normal = Vector3(0, 1, 0)  # Default normal
                    
                    vertex_idx = len(io_mesh.vertices)
                    io_mesh.vertices.append(v)
                    polygon.indicies.append(vertex_idx)
            
            io_mesh.polygons.append(polygon)
        
        return io_mesh
    
    def _run_final_export(self, char_name: str, blend_only: bool, skip_models: bool, skip_animations: bool) -> bool:
        """Run the final Blender export for a character (mirrors smd_anim_batch.bat)"""
        smd_path = self.hsd_export_dir / char_name / "models" / f"{char_name}.smd"
        dae_path = self.hsd_export_dir / char_name / "models" / f"{char_name}.dae"
        anim_path = self.hsd_export_dir / char_name / "animations"
        blend_output = self.final_export_dir / f"{char_name}.blend"
        
        # Ensure output directory exists
        self.final_export_dir.mkdir(parents=True, exist_ok=True)

        # Check required files (batch behavior)
        if not smd_path.exists():
            if skip_models:
                color_print(f"WARNING: No SMD file for {char_name}, but --skip-models flag is set.", Colors.WARNING)
            else:
                color_print(f"ERROR: Could not find SMD file for {char_name}: {smd_path}", Colors.FAIL)
                return False

        if not dae_path.exists():
            if skip_models:
                color_print(f"WARNING: No DAE file for {char_name}, but --skip-models flag is set.", Colors.WARNING)
            else:
                color_print(f"ERROR: Could not find DAE file for {char_name}: {dae_path}", Colors.FAIL)
                return False

        if not anim_path.exists():
            if skip_animations:
                color_print(f"WARNING: No animations directory for {char_name}, but --skip-animations flag is set.", Colors.WARNING)
                anim_path.mkdir(parents=True, exist_ok=True)
            else:
                color_print(f"ERROR: Could not find animations directory for {char_name}: {anim_path}", Colors.FAIL)
                return False
        
        # Ensure required scripts exist (batch behavior)
        app_dir = self.project_root / "final-export" / "app"
        blender_script = app_dir / "maya_anim_batch_importer.py"
        anim_converter = app_dir / "anim_converter.py"
        smd_to_blend = app_dir / "smd_to_blend_cli.py"

        if not blender_script.exists():
            color_print(f"Error: maya_anim_batch_importer.py not found in {app_dir}", Colors.FAIL)
            return False
        if not anim_converter.exists():
            color_print(f"Error: anim_converter.py not found in {app_dir}", Colors.FAIL)
            return False
        if not smd_to_blend.exists():
            color_print(f"Error: smd_to_blend_cli.py not found in {app_dir}", Colors.FAIL)
            return False

        # Check for animations (batch behavior)
        anim_files = list(anim_path.glob("*.anim"))
        if len(anim_files) == 0:
            color_print(f"Error: No .anim files found in {anim_path}", Colors.FAIL)
            return False

        # Build Blender command
        cmd = [
            self.blender_path,
            "--background",
            "--python", str(blender_script),
            "--",
            str(smd_path),
            str(dae_path),
            str(anim_path),
            str(blend_output),
        ]

        if not blend_only:
            cmd.append("--glb")

        cmd.append("--batch")
        
        color_print(f"Running Blender...", Colors.CYAN)
        
        try:
            max_retries = 3
            for attempt in range(1, max_retries + 1):
                if attempt > 1 and blend_output.exists():
                    try:
                        blend_output.unlink()
                    except Exception:
                        pass

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    cwd=str(app_dir)
                )

                if blend_output.exists():
                    color_print(f"✓ Successfully exported {char_name} (attempt {attempt}/{max_retries})", Colors.GREEN)
                    return True

                if attempt < max_retries:
                    color_print(f"Retry {attempt + 1}/{max_retries}...", Colors.WARNING)

            color_print(f"Failed after {max_retries} attempts", Colors.FAIL)
            if result.stderr:
                print(result.stderr[-500:])
            return False
        except Exception as e:
            color_print(f"Error running Blender: {e}", Colors.FAIL)
            return False


def main():
    parser = argparse.ArgumentParser(
        description="Melee Blender Export Tool - Extract and convert Melee character models and animations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python melee_exporter.py /path/to/melee.iso
  python melee_exporter.py melee.iso --character Mario
  python melee_exporter.py melee.iso --skip-animations
  python melee_exporter.py melee.iso --blend-only
        """
    )
    
    parser.add_argument("iso_path", help="Path to the Melee ISO file")
    parser.add_argument("--character", "-c", help="Only process specified character")
    parser.add_argument("--skip-animations", action="store_true", help="Skip animation extraction")
    parser.add_argument("--skip-models", action="store_true", help="Skip model extraction")
    parser.add_argument("--blend-only", action="store_true", help="Only output .blend files, skip GLB")
    parser.add_argument("--no-blender", action="store_true", help="Use pure Python GLB export (no Blender required)")
    parser.add_argument("--force", "-f", action="store_true", help="Force re-extraction even if files exist")
    parser.add_argument("--list-characters", action="store_true", help="List all available characters and exit")
    
    args = parser.parse_args()
    
    script_dir = Path(__file__).parent.absolute()
    exporter = MeleeExporter(script_dir)
    
    if args.list_characters:
        print("Available characters:")
        for char in exporter.get_character_list():
            print(f"  - {char}")
        return 0
    
    success = exporter.run_pipeline(
        iso_path=args.iso_path,
        skip_animations=args.skip_animations,
        skip_models=args.skip_models,
        only_character=args.character,
        blend_only=args.blend_only,
        no_blender=args.no_blender,
        force_extract=args.force
    )
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
