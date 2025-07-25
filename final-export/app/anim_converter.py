#!/usr/bin/env python3
"""
Maya .anim to JSON Animation Converter

This CLI tool converts Maya .anim files to a modular JSON format that can be
easily imported into Blender projects with existing bone structures.

Usage:
    python anim_converter.py input.anim [output.json]
    python anim_converter.py --batch input_directory output_directory
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any


class ANIMKey:
    """Represents a single animation keyframe"""
    def __init__(self, input_time: float = 0, output_value: float = 0):
        self.input = input_time
        self.output = output_value
        self.intan = "linear"
        self.outtan = "linear"
        self.t1 = 0.0
        self.w1 = 1.0
        self.t2 = 0.0
        self.w2 = 1.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "time": self.input,
            "value": self.output,
            "in_tangent": self.intan,
            "out_tangent": self.outtan,
            "in_angle": self.t1,
            "in_weight": self.w1,
            "out_angle": self.t2,
            "out_weight": self.w2
        }


class ANIMTrack:
    """Represents an animation track for a specific property"""
    def __init__(self):
        self.track_type = "translateX"
        self.input = "time"
        self.output = "linear"
        self.pre_infinity = "constant"
        self.post_infinity = "constant"
        self.weighted = False
        self.animkeys: List[ANIMKey] = []
    
    def get_component_index(self) -> int:
        """Get the component index (0=X, 1=Y, 2=Z, 3=W)"""
        if self.track_type.endswith("X"):
            return 0
        elif self.track_type.endswith("Y"):
            return 1
        elif self.track_type.endswith("Z"):
            return 2
        elif self.track_type.endswith("W"):
            return 3
        else:
            return 0
    
    def get_control_type(self) -> str:
        """Get the control type (translate, rotate, scale, visibility)"""
        if "translate" in self.track_type:
            return "translate"
        if "rotate" in self.track_type:
            return "rotate"
        if "scale" in self.track_type:
            return "scale"
        if "visibility" in self.track_type:
            return "visibility"
        return "unknown"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "track_type": self.track_type,
            "control_type": self.get_control_type(),
            "component_index": self.get_component_index(),
            "input": self.input,
            "output": self.output,
            "pre_infinity": self.pre_infinity,
            "post_infinity": self.post_infinity,
            "weighted": self.weighted,
            "keyframes": [key.to_dict() for key in self.animkeys]
        }


class ANIMNode:
    """Represents an animated bone/object"""
    def __init__(self, name: str = ""):
        self.name = name
        self.animtracks: List[ANIMTrack] = []
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "tracks": [track.to_dict() for track in self.animtracks]
        }


class ANIMHeader:
    """Represents the header information of an .anim file"""
    def __init__(self):
        self.anim_version = "1.1"
        self.maya_version = "2015"
        self.start_time = 1
        self.end_time = 1
        self.start_unitless = 0
        self.end_unitless = 0
        self.time_unit = "ntscf"
        self.linear_unit = "cm"
        self.angular_unit = "deg"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "anim_version": self.anim_version,
            "maya_version": self.maya_version,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "time_unit": self.time_unit,
            "linear_unit": self.linear_unit,
            "angular_unit": self.angular_unit
        }


class ANIMFile:
    """Main class for handling Maya .anim files"""
    def __init__(self):
        self.header = ANIMHeader()
        self.animnodes: List[ANIMNode] = []
    
    def parse_file(self, file_path: str) -> bool:
        """Parse a Maya .anim file"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                current_track = None
                
                while True:
                    line = f.readline()
                    if not line:
                        break
                    
                    args = line.strip().replace(";", "").split(' ')
                    
                    if not args[0]:
                        continue
                    
                    if args[0] == "animVersion":
                        self.header.anim_version = args[1]
                    elif args[0] == "mayaVersion":
                        self.header.maya_version = args[1]
                    elif args[0] == "timeUnit":
                        self.header.time_unit = args[1]
                    elif args[0] == "linearUnit":
                        self.header.linear_unit = args[1]
                    elif args[0] == "angularUnit":
                        self.header.angular_unit = args[1]
                    elif args[0] == "startTime":
                        self.header.start_time = int(args[1])
                    elif args[0] == "endTime":
                        self.header.end_time = int(args[1])
                    elif args[0] == "anim":
                        # Parse node name
                        if len(args) == 7:
                            node_name = args[3]
                            track_type = args[2]
                        else:
                            node_name = args[1]
                            track_type = None
                        
                        # Find existing node or create new one
                        current_node = None
                        for node in self.animnodes:
                            if node.name == node_name:
                                current_node = node
                                break
                        
                        if current_node is None:
                            current_node = ANIMNode(node_name)
                            self.animnodes.append(current_node)
                        
                        # Create new track
                        if track_type:
                            current_track = ANIMTrack()
                            current_track.track_type = track_type
                            current_node.animtracks.append(current_track)
                        else:
                            current_track = None
                            
                    elif args[0] == "animData":
                        if current_track is None:
                            continue
                        
                        self._parse_anim_data(f, current_track)
            
            return True
            
        except Exception as e:
            print(f"Error parsing file {file_path}: {e}")
            return False
    
    def _parse_anim_data(self, file_handle, track: ANIMTrack):
        """Parse the animData section"""
        while True:
            data_line = file_handle.readline()
            if not data_line or "}" in data_line:
                break
            
            data_args = data_line.strip().replace(";", "").split(' ')
            
            if data_args[0] == "input":
                track.input = data_args[1]
            elif data_args[0] == "output":
                track.output = data_args[1]
            elif data_args[0] == "weighted":
                track.weighted = data_args[1] == "1"
            elif data_args[0] == "preInfinity":
                track.pre_infinity = data_args[1]
            elif data_args[0] == "postInfinity":
                track.post_infinity = data_args[1]
            elif data_args[0] == "keys":
                self._parse_keys(file_handle, track)
    
    def _parse_keys(self, file_handle, track: ANIMTrack):
        """Parse the keyframe data"""
        while True:
            key_line = file_handle.readline()
            if not key_line or "}" in key_line:
                break
            
            key_args = key_line.strip().replace(";", "").split(" ")
            
            key = ANIMKey()
            key.input = float(key_args[0])
            key.output = float(key_args[1])
            
            if len(key_args) >= 7:
                key.intan = key_args[2]
                key.outtan = key_args[3]
            
            if len(key_args) > 8:
                key.t1 = float(key_args[7])
                key.w1 = float(key_args[8])
            
            if len(key_args) > 10:
                key.t2 = float(key_args[9])
                key.w2 = float(key_args[10])
            
            # Only include keys within the time range
            if key.input <= self.header.end_time:
                track.animkeys.append(key)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the animation data to a dictionary for JSON export"""
        return {
            "header": self.header.to_dict(),
            "nodes": [node.to_dict() for node in self.animnodes],
            "metadata": {
                "converter_version": "1.0",
                "source_format": "maya_anim",
                "bone_count": len(self.animnodes),
                "frame_range": [self.header.start_time, self.header.end_time]
            }
        }
    
    def save_json(self, file_path: str) -> bool:
        """Save the animation data as JSON"""
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving JSON file {file_path}: {e}")
            return False


def convert_single_file(input_path: str, output_path: Optional[str] = None) -> bool:
    """Convert a single .anim file to JSON"""
    input_file = Path(input_path)
    
    if not input_file.exists():
        print(f"Error: Input file '{input_path}' does not exist.")
        return False
    
    if not input_file.suffix.lower() == '.anim':
        print(f"Warning: Input file '{input_path}' does not have .anim extension.")
    
    # Determine output path
    if output_path is None:
        output_path = input_file.with_suffix('.json')
    else:
        output_path = Path(output_path)
    
    print(f"Converting: {input_path} -> {output_path}")
    
    # Parse and convert
    anim_file = ANIMFile()
    if not anim_file.parse_file(str(input_file)):
        return False
    
    if not anim_file.save_json(str(output_path)):
        return False
    
    print(f"Successfully converted! Found {len(anim_file.animnodes)} animated bones.")
    return True


def convert_batch(input_dir: str, output_dir: str) -> bool:
    """Convert all .anim files in a directory"""
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    
    if not input_path.exists():
        print(f"Error: Input directory '{input_dir}' does not exist.")
        return False
    
    # Create output directory if it doesn't exist
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Find all .anim files
    anim_files = list(input_path.glob("*.anim"))
    
    if not anim_files:
        print(f"No .anim files found in '{input_dir}'.")
        return False
    
    print(f"Found {len(anim_files)} .anim files to convert.")
    
    success_count = 0
    for anim_file in anim_files:
        output_file = output_path / anim_file.with_suffix('.json').name
        if convert_single_file(str(anim_file), str(output_file)):
            success_count += 1
    
    print(f"Successfully converted {success_count}/{len(anim_files)} files.")
    return success_count == len(anim_files)


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Convert Maya .anim files to modular JSON format for Blender import"
    )
    
    parser.add_argument(
        "input",
        help="Input .anim file or directory (for batch mode)"
    )
    
    parser.add_argument(
        "output",
        nargs="?",
        help="Output .json file or directory (optional, defaults to same name/location)"
    )
    
    parser.add_argument(
        "--batch",
        action="store_true",
        help="Batch convert all .anim files in input directory"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="Maya Anim Converter 1.0"
    )
    
    args = parser.parse_args()
    
    if args.batch:
        success = convert_batch(args.input, args.output or (args.input + "_converted"))
    else:
        success = convert_single_file(args.input, args.output)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
