#!/usr/bin/env python3
"""
HSD Exporter CLI - Cross-Platform Python Implementation

This is the main entry point for exporting models and animations from
Melee's .dat files. It uses the 1:1 Python port of HSDLib.

Usage:
    python hsd_export_cli.py <model.dat> <anim.dat> <output_dir> [--character NAME]
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List, Optional

# Support both module and standalone usage
try:
    from .hsd_raw import HSDRawFile, HSDJOBJ, HSDFigaTree
    from .fighter_aj_manager import FighterAJManager
    from .maya_anim_exporter import MayaAnimExporter
    from .model_exporter import ModelExporter, Skeleton
except ImportError:
    from hsd_raw import HSDRawFile, HSDJOBJ, HSDFigaTree
    from fighter_aj_manager import FighterAJManager
    from maya_anim_exporter import MayaAnimExporter
    from model_exporter import ModelExporter, Skeleton


class HSDExportCLI:
    """
    Command-line interface for HSD file export.
    Mirrors functionality of HSDCliExporter and HSDCliAnimExporter.
    """
    
    def __init__(self, verbose: bool = True):
        self.verbose = verbose
    
    def log(self, message: str):
        if self.verbose:
            print(message)
    
    def export_model(self, dat_path: str, output_dir: str, base_name: str) -> Optional[Skeleton]:
        """
        Export skeleton from a .dat file to SMD, DAE, and GLB formats.
        
        Args:
            dat_path: Path to the .dat file
            output_dir: Output directory
            base_name: Base name for output files
            
        Returns:
            Skeleton object if successful, None otherwise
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
        for root in hsd_file.roots:
            # Check if this looks like a JOBJ by examining the structure
            # JOBJs have specific flags at offset 0x04
            if root.data and root.data._s:
                struct = root.data._s
                # Try to create a JOBJ from it
                try:
                    jobj = HSDJOBJ(struct)
                    # Check if it has valid data (non-zero flags or has children)
                    if jobj.flags != 0 or jobj.child is not None:
                        root_jobj = jobj
                        self.log(f"Using root: {root.name}")
                        break
                except:
                    pass
        
        if root_jobj is None:
            self.log("No JOBJ root found. Cannot export model.")
            return None
        
        # Extract skeleton
        self.log("Extracting skeleton...")
        skeleton = ModelExporter.extract_skeleton(root_jobj)
        self.log(f"Found {len(skeleton.bones)} bones")
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Export to SMD
        smd_path = os.path.join(output_dir, f"{base_name}.smd")
        self.log(f"Exporting to {smd_path}...")
        ModelExporter.export_smd(skeleton, smd_path)
        
        # Export to DAE
        dae_path = os.path.join(output_dir, f"{base_name}.dae")
        self.log(f"Exporting to {dae_path}...")
        ModelExporter.export_dae(skeleton, dae_path)
        
        # Export to GLB
        glb_path = os.path.join(output_dir, f"{base_name}.glb")
        self.log(f"Exporting to {glb_path}...")
        ModelExporter.export_glb(skeleton, glb_path)
        
        self.log("Model export complete.")
        return skeleton
    
    def export_animations(self, aj_dat_path: str, output_dir: str) -> int:
        """
        Export animations from an AJ .dat file to Maya .anim format.
        
        Args:
            aj_dat_path: Path to the animation .dat file
            output_dir: Output directory for .anim files
            
        Returns:
            Number of animations exported
        """
        self.log(f"Loading animations from {aj_dat_path}...")
        
        try:
            with open(aj_dat_path, 'rb') as f:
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
            anim_data = aj_manager.get_animation_data(symbol)
            if anim_data:
                # Clean symbol name for filename
                clean_name = symbol.replace(":", "_").replace("/", "_").replace("\\", "_")
                anim_path = os.path.join(output_dir, f"{clean_name}.anim")
                
                try:
                    MayaAnimExporter.export_animation(anim_path, anim_data, symbol)
                    exported += 1
                    if self.verbose and exported % 10 == 0:
                        self.log(f"  Exported {exported}/{len(symbols)} animations...")
                except Exception as e:
                    self.log(f"  Warning: Failed to export {symbol}: {e}")
        
        self.log(f"Animation export complete. Exported {exported} animations.")
        return exported
    
    def export_character(self, model_dat: str, anim_dat: str, output_dir: str, 
                         character_name: str = "character"):
        """
        Export complete character with skeleton and animations.
        
        Args:
            model_dat: Path to model .dat file (e.g., PlFx.dat)
            anim_dat: Path to animation .dat file (e.g., PlFxAJ.dat)
            output_dir: Output directory
            character_name: Name for output files
        """
        self.log(f"Exporting character: {character_name}")
        self.log("-" * 50)
        
        # Export model/skeleton
        model_output = os.path.join(output_dir, "model")
        skeleton = self.export_model(model_dat, model_output, character_name)
        
        if skeleton:
            self.log("")
            # Export animations
            anim_output = os.path.join(output_dir, "animations")
            self.export_animations(anim_dat, anim_output)
        
        self.log("-" * 50)
        self.log(f"Character export complete!")


def main():
    parser = argparse.ArgumentParser(
        description="Export Melee character models and animations"
    )
    parser.add_argument("model_dat", help="Path to model .dat file")
    parser.add_argument("output_dir", help="Output directory")
    parser.add_argument("--anim", "-a", help="Path to animation .dat file (AJ file)")
    parser.add_argument("--name", "-n", default="character", 
                        help="Character name for output files")
    parser.add_argument("--quiet", "-q", action="store_true",
                        help="Suppress output")
    
    args = parser.parse_args()
    
    exporter = HSDExportCLI(verbose=not args.quiet)
    
    if args.anim:
        exporter.export_character(
            args.model_dat, args.anim, args.output_dir, args.name
        )
    else:
        exporter.export_model(
            args.model_dat, args.output_dir, args.name
        )


if __name__ == "__main__":
    main()
