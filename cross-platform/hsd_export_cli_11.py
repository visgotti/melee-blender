#!/usr/bin/env python3
"""
HSD Exporter CLI - 1:1 Port from C# HSDCliExporter

This is the main cross-platform CLI for exporting models and animations from
Melee's .dat files, providing 100% parity with the Windows HSDCliExporter.

Usage:
    python hsd_export_cli_11.py -inputFile model.dat -outputDir ./output [--format dae|glb]
    python hsd_export_cli_11.py -baseFile model.dat -ajFile anim.dat -outputDir ./output
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List, Optional, Dict
import json

# Support both module and standalone usage
try:
    from .hsd_raw import HSDRawFile, HSDJOBJ, HSDFigaTree
    from .fighter_aj_manager import FighterAJManager
    from .maya_anim_exporter import MayaAnimExporter
    from .model_exporter_11 import ModelExporter, ModelExportSettings, JointMap
    from .sbm_fighter_data import SBM_FighterData, SBM_FighterActionTable
    from .ionet_11 import IOScene
except ImportError:
    from hsd_raw import HSDRawFile, HSDJOBJ, HSDFigaTree
    from fighter_aj_manager import FighterAJManager
    from maya_anim_exporter import MayaAnimExporter
    from model_exporter_11 import ModelExporter, ModelExportSettings, JointMap
    from sbm_fighter_data import SBM_FighterData, SBM_FighterActionTable
    from ionet_11 import IOScene


def make_safe_filename(name: str) -> str:
    """Create a safe filename from a symbol name"""
    unsafe_chars = [':', '/', '\\', '<', '>', '"', '|', '?', '*']
    result = name
    for ch in unsafe_chars:
        result = result.replace(ch, '_')
    return result


class HSDExportCLI11:
    """
    Command-line interface for HSD file export.
    Direct 1:1 port of HSDCliExporter/Program.cs and HSDCliAnimExporter/Program.cs
    """
    
    def __init__(self, verbose: bool = True):
        self.verbose = verbose
    
    def log(self, message: str):
        if self.verbose:
            print(message)
    
    def export_model(self, dat_path: str, output_dir: str, 
                     export_textures: bool = True,
                     export_mesh: bool = True,
                     format: str = "dae") -> Optional[IOScene]:
        """
        Export model from a .dat file to DAE, SMD, or GLB format.
        Direct port of HSDCliExporter.ProcessFile().
        
        Args:
            dat_path: Path to the .dat file
            output_dir: Output directory
            export_textures: Whether to export textures
            export_mesh: Whether to export mesh (or skeleton only)
            format: Output format (dae, smd, glb)
            
        Returns:
            IOScene if successful, None otherwise
        """
        self.log(f"Loading model from {dat_path}...")
        
        try:
            hsd_file = HSDRawFile(file_path=dat_path)
        except Exception as e:
            self.log(f"Error loading file: {e}")
            return None
        
        # Print available roots for debugging
        self.log("Available roots in file:")
        for root in hsd_file.roots:
            self.log(f"  - {root.name}")
        
        # Find JOBJ root (skeleton)
        root_jobj = None
        root_name = None
        for root in hsd_file.roots:
            if root.data and root.data._s:
                struct = root.data._s
                try:
                    jobj = HSDJOBJ(struct)
                    if jobj.flags != 0 or jobj.child is not None or jobj.dobj is not None:
                        root_jobj = jobj
                        root_name = root.name
                        self.log(f"Using root: {root.name}")
                        break
                except:
                    pass
        
        if root_jobj is None:
            self.log("No JOBJ root found. Cannot export model.")
            return None
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Set up export settings
        settings = ModelExportSettings(
            directory=output_dir,
            export_textures=export_textures,
            export_mesh=export_mesh,
            export_bind_pose=True,
            optimize=True,
            flip_uvs=True
        )
        
        # Export using ModelExporter
        self.log("Exporting model...")
        scene = ModelExporter.export_file_to_scene(root_jobj, settings)
        
        if scene is None:
            self.log("Failed to export scene.")
            return None
        
        # Get base name from file
        base_name = Path(dat_path).stem
        
        # Export to requested format
        if format.lower() == "dae":
            dae_path = os.path.join(output_dir, f"{base_name}.dae")
            self.log(f"Exporting to {dae_path}...")
            scene.export_dae(dae_path)
        elif format.lower() == "smd":
            smd_path = os.path.join(output_dir, f"{base_name}.smd")
            self.log(f"Exporting to {smd_path}...")
            scene.export_smd(smd_path)
        elif format.lower() == "glb":
            glb_path = os.path.join(output_dir, f"{base_name}.glb")
            self.log(f"Exporting to {glb_path}...")
            scene.export_glb(glb_path)
        else:
            self.log(f"Unknown format: {format}")
        
        self.log("Model export complete.")
        return scene
    
    def export_animations_from_aj(self, aj_path: str, output_dir: str, 
                                   export_json: bool = False,
                                   export_anim: bool = True) -> int:
        """
        Export animations from an AJ .dat file.
        Direct port of HSDCliAnimExporter.ProcessAJFile().
        
        Args:
            aj_path: Path to the animation .dat file (AJ file)
            output_dir: Output directory for .anim files
            export_json: Whether to export JSON metadata
            export_anim: Whether to export .anim files
            
        Returns:
            Number of animations exported
        """
        self.log(f"Processing AJ file: {aj_path}")
        
        try:
            with open(aj_path, 'rb') as f:
                aj_data = f.read()
        except Exception as e:
            self.log(f"Error loading file: {e}")
            return 0
        
        # Scan animation data
        aj_manager = FighterAJManager()
        aj_manager.scan_aj_data(aj_data)
        
        symbols = aj_manager.get_animation_symbols()
        self.log(f"Found {len(symbols)} animations")
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        exported = 0
        for symbol in symbols:
            try:
                anim_data = aj_manager.get_animation_data(symbol)
                if not anim_data or len(anim_data) == 0:
                    continue
                
                # Create safe filename
                safe_symbol = make_safe_filename(symbol)
                
                # Save raw animation data
                dat_path = os.path.join(output_dir, f"{safe_symbol}.dat")
                with open(dat_path, 'wb') as f:
                    f.write(anim_data)
                
                # Export as .anim
                if export_anim:
                    try:
                        anim_path = os.path.join(output_dir, f"{safe_symbol}.anim")
                        MayaAnimExporter.export_animation(anim_path, anim_data, symbol)
                    except Exception as e:
                        self.log(f"  Warning: Failed to export .anim for '{symbol}': {e}")
                
                exported += 1
                if self.verbose and exported % 50 == 0:
                    self.log(f"  Exported {exported}/{len(symbols)} animations...")
                    
            except Exception as e:
                self.log(f"  Warning: Failed to export '{symbol}': {e}")
        
        self.log(f"Animation export complete. Exported {exported} animations.")
        return exported
    
    def export_fighter_animations(self, base_path: str, aj_path: str, output_dir: str,
                                   export_json: bool = False,
                                   export_anim: bool = True) -> int:
        """
        Export animations using the fighter's action table for proper naming.
        Direct port of HSDCliAnimExporter.ProcessFighterAnimations().
        
        Args:
            base_path: Path to base fighter .dat file (e.g., PlFx.dat)
            aj_path: Path to animation .dat file (e.g., PlFxAJ.dat)
            output_dir: Output directory for animations
            export_json: Whether to export JSON metadata
            export_anim: Whether to export .anim files
            
        Returns:
            Number of animations exported
        """
        self.log(f"Processing fighter animations:")
        self.log(f"  Base file: {base_path}")
        self.log(f"  AJ file:   {aj_path}")
        self.log(f"  Output:    {output_dir}")
        
        try:
            # Load base fighter file
            base_file = HSDRawFile(file_path=base_path)
            if not base_file.roots or base_file.roots[0].data is None:
                self.log("Error: No valid data found in base fighter file.")
                return 0
            
            # Check if it contains SBM_FighterData
            fighter_data = SBM_FighterData(base_file.roots[0].data._s)
            action_table = fighter_data.fighter_action_table
            
            if action_table is None:
                self.log("Error: No action table found in fighter data. Falling back to AJ-only mode.")
                return self.export_animations_from_aj(aj_path, output_dir, export_json, export_anim)
            
            actions = action_table.commands
            if not actions:
                self.log("Error: Action table is empty.")
                return 0
            
            self.log(f"Found {len(actions)} actions in fighter data.")
            
            # Create output directory
            os.makedirs(output_dir, exist_ok=True)
            
            exported = 0
            
            # Read AJ file
            with open(aj_path, 'rb') as aj_file:
                aj_data = aj_file.read()
                
                for action in actions:
                    if action.name is None or action.animation_offset < 0 or action.animation_size <= 0:
                        continue
                    
                    try:
                        if self.verbose:
                            self.log(f"  Processing: {action.name} (Offset: 0x{action.animation_offset:X}, Size: 0x{action.animation_size:X})")
                        
                        # Read animation data from AJ file
                        anim_data = aj_data[action.animation_offset:action.animation_offset + action.animation_size]
                        
                        if len(anim_data) == 0:
                            continue
                        
                        # Create safe filename
                        safe_name = make_safe_filename(action.name)
                        
                        # Save raw animation data
                        dat_path = os.path.join(output_dir, f"{safe_name}.dat")
                        with open(dat_path, 'wb') as f:
                            f.write(anim_data)
                        
                        # Export as .anim
                        if export_anim:
                            try:
                                anim_path = os.path.join(output_dir, f"{safe_name}.anim")
                                MayaAnimExporter.export_animation(anim_path, anim_data, action.name)
                            except Exception as e:
                                self.log(f"    Warning: Failed to export .anim: {e}")
                        
                        exported += 1
                        
                    except Exception as e:
                        self.log(f"  Error processing '{action.name}': {e}")
            
            # Also process symbols from AJ that might not be in action table
            aj_manager = FighterAJManager()
            aj_manager.scan_aj_data(aj_data)
            action_names = {a.name for a in actions if a.name}
            
            for symbol in aj_manager.get_animation_symbols():
                if symbol in action_names:
                    continue
                
                try:
                    anim_data = aj_manager.get_animation_data(symbol)
                    if not anim_data or len(anim_data) == 0:
                        continue
                    
                    safe_symbol = make_safe_filename(symbol)
                    dat_path = os.path.join(output_dir, f"{safe_symbol}.dat")
                    
                    with open(dat_path, 'wb') as f:
                        f.write(anim_data)
                    
                    if export_anim:
                        try:
                            anim_path = os.path.join(output_dir, f"{safe_symbol}.anim")
                            MayaAnimExporter.export_animation(anim_path, anim_data, symbol)
                        except:
                            pass
                    
                    exported += 1
                    
                except Exception as e:
                    self.log(f"  Warning: Failed to export '{symbol}': {e}")
            
            # Export metadata
            if export_json:
                metadata = {
                    "base_file": os.path.basename(base_path),
                    "aj_file": os.path.basename(aj_path),
                    "animation_count": exported,
                    "actions": [
                        {
                            "name": a.name,
                            "offset": a.animation_offset,
                            "size": a.animation_size
                        }
                        for a in actions if a.name
                    ]
                }
                
                meta_path = os.path.join(output_dir, "metadata.json")
                with open(meta_path, 'w') as f:
                    json.dump(metadata, f, indent=2)
            
            self.log(f"Successfully exported {exported} animations.")
            return exported
            
        except Exception as e:
            self.log(f"Error: {e}")
            import traceback
            traceback.print_exc()
            return 0
    
    def export_character_complete(self, model_path: str, aj_path: str, output_dir: str,
                                   format: str = "dae"):
        """
        Export complete character with model, textures, and animations.
        
        Args:
            model_path: Path to model .dat file
            aj_path: Path to animation .dat file (AJ file)
            output_dir: Output directory
            format: Model output format (dae, glb, smd)
        """
        self.log(f"=" * 60)
        self.log(f"Exporting complete character")
        self.log(f"=" * 60)
        
        # Export model
        model_output = os.path.join(output_dir, "model")
        scene = self.export_model(model_path, model_output, format=format)
        
        if scene:
            self.log("")
            # Export animations
            anim_output = os.path.join(output_dir, "animations")
            self.export_fighter_animations(model_path, aj_path, anim_output)
        
        self.log(f"=" * 60)
        self.log(f"Character export complete!")
        self.log(f"=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="Export Melee character models and animations (1:1 port of HSDCliExporter)"
    )
    
    # Named parameters (matching C# CLI)
    parser.add_argument("-inputFile", dest="input_file", help="Path to input .dat file")
    parser.add_argument("-outputDir", dest="output_dir", help="Output directory")
    parser.add_argument("-baseFile", dest="base_file", help="Path to base fighter .dat file")
    parser.add_argument("-ajFile", dest="aj_file", help="Path to animation AJ .dat file")
    
    # Options
    parser.add_argument("--format", "-f", default="dae", choices=["dae", "smd", "glb"],
                        help="Output format for models")
    parser.add_argument("--json", action="store_true", help="Export JSON metadata")
    parser.add_argument("--anim", action="store_true", default=True, 
                        help="Export .anim files (default: true)")
    parser.add_argument("--textures", action="store_true", default=True,
                        help="Export textures (default: true)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--quiet", "-q", action="store_true", help="Suppress output")
    
    args = parser.parse_args()
    
    exporter = HSDExportCLI11(verbose=not args.quiet)
    
    # Check for base+AJ mode (fighter with action table)
    if args.base_file and args.aj_file and args.output_dir:
        exporter.export_character_complete(
            args.base_file, args.aj_file, args.output_dir, args.format
        )
    # Check for single file mode
    elif args.input_file and args.output_dir:
        if "AJ" in args.input_file.upper():
            exporter.export_animations_from_aj(
                args.input_file, args.output_dir, 
                export_json=args.json, export_anim=args.anim
            )
        else:
            exporter.export_model(
                args.input_file, args.output_dir,
                export_textures=args.textures,
                format=args.format
            )
    else:
        parser.print_help()
        print("\nExamples:")
        print("  Export model:      python hsd_export_cli_11.py -inputFile PlFx.dat -outputDir ./output")
        print("  Export fighter:    python hsd_export_cli_11.py -baseFile PlFx.dat -ajFile PlFxAJ.dat -outputDir ./output")
        print("  Export animations: python hsd_export_cli_11.py -inputFile PlFxAJ.dat -outputDir ./output")


if __name__ == "__main__":
    main()
