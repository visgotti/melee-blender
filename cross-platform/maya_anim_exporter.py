#!/usr/bin/env python3
"""
Maya Animation Exporter - Python Port

This is a 1:1 port of the C# HSDCliAnimExporter/MayaAnimExporter.cs
for exporting HSD animations to Maya .anim format.
"""

import math
from typing import List, Optional
from dataclasses import dataclass, field
from enum import Enum

# Support both module and standalone usage
try:
    from .hsd_raw import (
        HSDRawFile, HSDFigaTree, HSDTrack, HSDJOBJ,
        JointTrackType, GXInterpolationType, FOBJKey,
        FOBJPlayer, FOBJFrameDecoder
    )
except ImportError:
    from hsd_raw import (
        HSDRawFile, HSDFigaTree, HSDTrack, HSDJOBJ,
        JointTrackType, GXInterpolationType, FOBJKey,
        FOBJPlayer, FOBJFrameDecoder
    )


class TrackType(Enum):
    translateX = "translateX"
    translateY = "translateY"
    translateZ = "translateZ"
    rotateX = "rotateX"
    rotateY = "rotateY"
    rotateZ = "rotateZ"
    rotateW = "rotateW"
    scaleX = "scaleX"
    scaleY = "scaleY"
    scaleZ = "scaleZ"
    visibility = "visibility"


class ControlType(Enum):
    translate = "translate"
    rotate = "rotate"
    scale = "scale"
    visibility = "visibility"


class InfinityType(Enum):
    constant = "constant"
    linear = "linear"
    cycle = "cycle"
    cycleRelative = "cycleRelative"
    oscillate = "oscillate"


class InputType(Enum):
    time = "time"


class OutputType(Enum):
    linear = "linear"
    angular = "angular"
    time = "time"


@dataclass
class AnimKey:
    """A simplified key class for representing animation keyframes"""
    input: float = 0.0
    output: float = 0.0
    intan: str = "linear"
    outtan: str = "linear"
    t1: float = 0.0
    w1: float = 1.0
    t2: float = 0.0
    w2: float = 1.0


@dataclass
class MayaTrack:
    control_type: ControlType = ControlType.translate
    type: TrackType = TrackType.translateX
    input: InputType = InputType.time
    output: OutputType = OutputType.linear
    pre_infinity: InfinityType = InfinityType.constant
    post_infinity: InfinityType = InfinityType.constant
    weighted: bool = False
    keys: List[AnimKey] = field(default_factory=list)
    
    def is_angular(self) -> bool:
        return self.control_type == ControlType.rotate
    
    def is_translation(self) -> bool:
        return self.control_type == ControlType.translate


@dataclass
class MayaNode:
    name: str = ""
    tracks: List[MayaTrack] = field(default_factory=list)


@dataclass
class AnimHeader:
    anim_version: float = 1.1
    maya_version: str = "2015"
    time_unit: str = "ntscf"
    linear_unit: str = "cm"
    angular_unit: str = "rad"
    start_time: float = 0.0
    end_time: float = 0.0


class MayaAnimExporter:
    """
    Maya animation file exporter with proper value scaling.
    Direct port of HSDCliAnimExporter/MayaAnimExporter.cs
    """
    
    def __init__(self):
        self.header = AnimHeader()
        self.nodes: List[MayaNode] = []
    
    @staticmethod
    def export_animation(file_path: str, anim_data: bytes, anim_name: str):
        """
        Exports a FigaTree animation to a Maya .anim file with proper value scaling.
        Direct port of ExportAnimation method.
        """
        # Parse the animation data
        anim_file = HSDRawFile(data=anim_data)
        if not anim_file.roots or anim_file.roots[0].data is None:
            return
        
        # Get root struct and parse as FigaTree
        root_struct = anim_file.roots[0].data._s
        figa_tree = HSDFigaTree(root_struct)
        
        MayaAnimExporter.export_figa_tree(file_path, figa_tree, anim_name)
    
    @staticmethod
    def export_figa_tree(file_path: str, figa_tree: HSDFigaTree, anim_name: str):
        """
        Exports a FigaTree animation to a Maya .anim file with proper value scaling.
        Direct port of ExportFigaTree method.
        """
        exporter = MayaAnimExporter()
        exporter.header.end_time = figa_tree.frame_count
        
        # Process all nodes
        nodes = figa_tree.nodes
        for node_index, node in enumerate(nodes):
            maya_node = MayaNode(name=f"JOBJ_{node_index}")
            exporter.nodes.append(maya_node)
            
            # Process all tracks
            for track in node.tracks:
                # Create maya track
                maya_track = MayaTrack()
                
                # Set track type based on JointTrackType
                track_type = track.joint_track_type
                
                if track_type == JointTrackType.HSD_A_J_ROTX:
                    maya_track.type = TrackType.rotateX
                    maya_track.control_type = ControlType.rotate
                    maya_track.output = OutputType.angular
                elif track_type == JointTrackType.HSD_A_J_ROTY:
                    maya_track.type = TrackType.rotateY
                    maya_track.control_type = ControlType.rotate
                    maya_track.output = OutputType.angular
                elif track_type == JointTrackType.HSD_A_J_ROTZ:
                    maya_track.type = TrackType.rotateZ
                    maya_track.control_type = ControlType.rotate
                    maya_track.output = OutputType.angular
                elif track_type == JointTrackType.HSD_A_J_SCAX:
                    maya_track.type = TrackType.scaleX
                    maya_track.control_type = ControlType.scale
                elif track_type == JointTrackType.HSD_A_J_SCAY:
                    maya_track.type = TrackType.scaleY
                    maya_track.control_type = ControlType.scale
                elif track_type == JointTrackType.HSD_A_J_SCAZ:
                    maya_track.type = TrackType.scaleZ
                    maya_track.control_type = ControlType.scale
                elif track_type == JointTrackType.HSD_A_J_TRAX:
                    maya_track.type = TrackType.translateX
                    maya_track.control_type = ControlType.translate
                elif track_type == JointTrackType.HSD_A_J_TRAY:
                    maya_track.type = TrackType.translateY
                    maya_track.control_type = ControlType.translate
                elif track_type == JointTrackType.HSD_A_J_TRAZ:
                    maya_track.type = TrackType.translateZ
                    maya_track.control_type = ControlType.translate
                else:
                    continue  # Skip unsupported track types
                
                maya_node.tracks.append(maya_track)
                
                # Process the track's buffer data to extract keyframes
                buffer = track.buffer
                if not buffer or len(buffer) == 0:
                    continue
                
                # Create FOBJ Player for proper tangent calculation
                fobj_keys = FOBJFrameDecoder.get_keys(
                    buffer, track.track_type,
                    track.value_format, track.value_scale,
                    track.tan_format, track.tan_scale,
                    track.start_frame
                )
                fobj_player = FOBJPlayer(fobj_keys, track.track_type)
                
                prev_state = None
                if maya_track.is_angular():
                    maya_track.output = OutputType.angular
                
                # Process each key in the track using FOBJ_Player approach
                for i, key in enumerate(fobj_player.keys):
                    # Skip slope keys as they don't generate actual keyframes
                    if key.interpolation_type == GXInterpolationType.HSD_A_OP_SLP:
                        continue
                    
                    # Get current state at this key frame
                    state = fobj_player.get_state(key.frame)
                    next_slope = (i + 1 < len(fobj_player.keys) and 
                                  fobj_player.keys[i + 1].interpolation_type == GXInterpolationType.HSD_A_OP_SLP)
                    
                    # Assuming last frame - if last frame shift frame information over
                    if key.frame == state.t1:
                        state.t0 = state.t1
                        state.p0 = state.p1
                        state.d0 = state.d1
                    
                    anim_key = AnimKey()
                    anim_key.input = state.t0
                    anim_key.output = state.p0
                    
                    # Set step type for constant and key
                    if state.op_intrp in (GXInterpolationType.HSD_A_OP_CON, GXInterpolationType.HSD_A_OP_KEY):
                        anim_key.intan = "auto"
                        anim_key.outtan = "step"
                    
                    # Set tangents for weighted slopes
                    if state.op_intrp in (GXInterpolationType.HSD_A_OP_SLP, 
                                          GXInterpolationType.HSD_A_OP_SPL0,
                                          GXInterpolationType.HSD_A_OP_SPL):
                        anim_key.t1 = state.d0
                        anim_key.t2 = state.d0
                        if next_slope and prev_state is not None:
                            anim_key.t1 = prev_state.d1
                        anim_key.intan = "spline"
                        anim_key.outtan = "spline"
                    
                    prev_state = state
                    
                    # Convert tangents from tan to degrees
                    anim_key.t1 = math.atan(anim_key.t1) * 180.0 / math.pi
                    anim_key.t2 = math.atan(anim_key.t2) * 180.0 / math.pi
                    
                    # Add final key
                    maya_track.keys.append(anim_key)
        
        # Save the animation to file
        exporter.save(file_path)
    
    def save(self, file_path: str):
        """
        Saves the Maya animation to a file.
        Direct port of Save method.
        """
        with open(file_path, 'w') as file:
            file.write(f"animVersion {self.header.anim_version};\n")
            file.write(f"mayaVersion {self.header.maya_version};\n")
            file.write(f"timeUnit {self.header.time_unit};\n")
            file.write(f"linearUnit {self.header.linear_unit};\n")
            file.write(f"angularUnit {self.header.angular_unit};\n")
            file.write(f"startTime {self.header.start_time};\n")
            file.write(f"endTime {self.header.end_time};\n")
            
            for node in self.nodes:
                track_index = 0
                if len(node.tracks) == 0:
                    # Add a special dummy line for nodes with no animation
                    file.write(f"anim {node.name} 0 1 {track_index};\n")
                    track_index += 1
                    continue
                
                for track in node.tracks:
                    # Format the anim line based on the control type
                    file.write(f"anim {track.control_type.value}.{track.type.value} {track.type.value} {node.name} 0 1 {track_index};\n")
                    track_index += 1
                    file.write("animData {\n")
                    file.write(f" input {track.input.value};\n")
                    file.write(f" output {track.output.value};\n")
                    file.write(f" weighted {1 if track.weighted else 0};\n")
                    file.write(f" preInfinity {track.pre_infinity.value};\n")
                    file.write(f" postInfinity {track.post_infinity.value};\n")
                    file.write(" keys {\n")
                    
                    for key in track.keys:
                        tanin = f" {key.t1} {key.w1}" if key.intan in ("spline", "fixed", "auto") else ""
                        tanout = f" {key.t2} {key.w2}" if key.outtan in ("spline", "fixed", "auto") else ""
                        file.write(f" {key.input} {key.output:.6f} {key.intan} {key.outtan} 1 1 0{tanin}{tanout};\n")
                    
                    file.write(" }\n")
                    file.write("}\n")
