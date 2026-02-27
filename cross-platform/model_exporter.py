#!/usr/bin/env python3
"""
Model Exporter - Python Port

This exports HSD skeletons (JOBJ trees) to SMD and DAE formats.
Based on HSDRawViewer/Converters/ModelExporter.cs
"""

import math
import struct
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field

# Support both module and standalone usage
try:
    from .hsd_raw import HSDRawFile, HSDJOBJ, HSDStruct
except ImportError:
    from hsd_raw import HSDRawFile, HSDJOBJ, HSDStruct


@dataclass
class Bone:
    """Represents a bone in the skeleton"""
    name: str = ""
    parent_index: int = -1
    rx: float = 0.0
    ry: float = 0.0
    rz: float = 0.0
    tx: float = 0.0
    ty: float = 0.0
    tz: float = 0.0
    sx: float = 1.0
    sy: float = 1.0
    sz: float = 1.0


@dataclass 
class Skeleton:
    """Represents a complete skeleton"""
    bones: List[Bone] = field(default_factory=list)
    
    def get_bone_by_name(self, name: str) -> Optional[Bone]:
        for bone in self.bones:
            if bone.name == name:
                return bone
        return None


class ModelExporter:
    """
    Exports HSD skeletons to various formats.
    Simplified port focused on skeleton export.
    """
    
    @staticmethod
    def extract_skeleton(jobj: HSDJOBJ, joint_names: List[str] = None) -> Skeleton:
        """
        Extract skeleton from JOBJ tree.
        
        Args:
            jobj: Root JOBJ
            joint_names: Optional list of joint names
            
        Returns:
            Skeleton with all bones
        """
        skeleton = Skeleton()
        ModelExporter._process_joints(jobj, skeleton, -1, joint_names, 0)
        return skeleton
    
    @staticmethod
    def _process_joints(jobj: HSDJOBJ, skeleton: Skeleton, parent_index: int,
                        joint_names: List[str], current_index: int) -> int:
        """Process JOBJ tree recursively"""
        bone_index = len(skeleton.bones)
        
        # Determine bone name
        if joint_names and current_index < len(joint_names):
            name = joint_names[current_index]
        else:
            name = jobj.class_name if jobj.class_name else f"JOBJ_{bone_index}"
        
        # Create bone
        bone = Bone(
            name=name,
            parent_index=parent_index,
            rx=jobj.RX,
            ry=jobj.RY,
            rz=jobj.RZ,
            tx=jobj.TX,
            ty=jobj.TY,
            tz=jobj.TZ,
            sx=jobj.SX,
            sy=jobj.SY,
            sz=jobj.SZ
        )
        skeleton.bones.append(bone)
        
        # Process children
        child_index = current_index + 1
        child = jobj.child
        while child:
            child_index = ModelExporter._process_joints(
                child, skeleton, bone_index, joint_names, child_index
            )
            child = child.next
        
        return child_index
    
    @staticmethod
    def export_smd(skeleton: Skeleton, file_path: str):
        """
        Export skeleton to SMD format.
        
        SMD is a simple text-based format used by Valve's Source engine.
        It's well supported by Blender and other 3D tools.
        """
        with open(file_path, 'w') as f:
            # Header
            f.write("version 1\n")
            
            # Nodes section (bones)
            f.write("nodes\n")
            for i, bone in enumerate(skeleton.bones):
                f.write(f'{i} "{bone.name}" {bone.parent_index}\n')
            f.write("end\n")
            
            # Skeleton section (bind pose)
            f.write("skeleton\n")
            f.write("time 0\n")
            for i, bone in enumerate(skeleton.bones):
                # SMD uses radians for rotation
                f.write(f'{i} {bone.tx:.6f} {bone.ty:.6f} {bone.tz:.6f} ')
                f.write(f'{bone.rx:.6f} {bone.ry:.6f} {bone.rz:.6f}\n')
            f.write("end\n")
            
            # Empty triangles section (skeleton only)
            f.write("triangles\n")
            f.write("end\n")
    
    @staticmethod
    def export_dae(skeleton: Skeleton, file_path: str):
        """
        Export skeleton to COLLADA DAE format.
        
        DAE is an XML-based format widely supported by 3D tools.
        """
        import xml.etree.ElementTree as ET
        from xml.dom import minidom
        
        # Create COLLADA root
        collada = ET.Element("COLLADA")
        collada.set("xmlns", "http://www.collada.org/2005/11/COLLADASchema")
        collada.set("version", "1.4.1")
        
        # Asset
        asset = ET.SubElement(collada, "asset")
        created = ET.SubElement(asset, "created")
        created.text = "2024-01-01T00:00:00"
        modified = ET.SubElement(asset, "modified")
        modified.text = "2024-01-01T00:00:00"
        up_axis = ET.SubElement(asset, "up_axis")
        up_axis.text = "Y_UP"
        
        # Library visual scenes
        lib_vs = ET.SubElement(collada, "library_visual_scenes")
        visual_scene = ET.SubElement(lib_vs, "visual_scene")
        visual_scene.set("id", "Scene")
        visual_scene.set("name", "Scene")
        
        # Build bone hierarchy
        def create_bone_node(bone_index: int, parent_node: ET.Element):
            bone = skeleton.bones[bone_index]
            node = ET.SubElement(parent_node, "node")
            node.set("id", bone.name)
            node.set("name", bone.name)
            node.set("type", "JOINT")
            
            # Add transform
            # Translation
            translate = ET.SubElement(node, "translate")
            translate.set("sid", "location")
            translate.text = f"{bone.tx} {bone.ty} {bone.tz}"
            
            # Rotation (Euler XYZ)
            rotate_z = ET.SubElement(node, "rotate")
            rotate_z.set("sid", "rotationZ")
            rotate_z.text = f"0 0 1 {math.degrees(bone.rz)}"
            
            rotate_y = ET.SubElement(node, "rotate")
            rotate_y.set("sid", "rotationY")
            rotate_y.text = f"0 1 0 {math.degrees(bone.ry)}"
            
            rotate_x = ET.SubElement(node, "rotate")
            rotate_x.set("sid", "rotationX")
            rotate_x.text = f"1 0 0 {math.degrees(bone.rx)}"
            
            # Scale
            scale = ET.SubElement(node, "scale")
            scale.set("sid", "scale")
            scale.text = f"{bone.sx} {bone.sy} {bone.sz}"
            
            # Process children
            for i, child_bone in enumerate(skeleton.bones):
                if child_bone.parent_index == bone_index:
                    create_bone_node(i, node)
            
            return node
        
        # Find root bones (parent_index == -1) and create hierarchy
        for i, bone in enumerate(skeleton.bones):
            if bone.parent_index == -1:
                create_bone_node(i, visual_scene)
        
        # Scene
        scene = ET.SubElement(collada, "scene")
        instance_vs = ET.SubElement(scene, "instance_visual_scene")
        instance_vs.set("url", "#Scene")
        
        # Write to file
        xml_str = ET.tostring(collada, encoding='unicode')
        dom = minidom.parseString(xml_str)
        with open(file_path, 'w') as f:
            f.write(dom.toprettyxml(indent="  "))
    
    @staticmethod
    def export_glb(skeleton: Skeleton, file_path: str):
        """
        Export skeleton to GLB (binary glTF) format.
        
        glTF is a modern format well supported by Godot and other game engines.
        This creates a simple skeleton-only GLB.
        """
        import json
        
        # Build glTF structure
        gltf = {
            "asset": {"version": "2.0", "generator": "melee-blender"},
            "scene": 0,
            "scenes": [{"name": "Scene", "nodes": []}],
            "nodes": []
        }
        
        # Build node hierarchy
        root_nodes = []
        for i, bone in enumerate(skeleton.bones):
            node = {
                "name": bone.name,
                "translation": [bone.tx, bone.ty, bone.tz],
                "rotation": ModelExporter._euler_to_quaternion(bone.rx, bone.ry, bone.rz),
                "scale": [bone.sx, bone.sy, bone.sz]
            }
            
            # Find children
            children = [j for j, b in enumerate(skeleton.bones) if b.parent_index == i]
            if children:
                node["children"] = children
            
            gltf["nodes"].append(node)
            
            if bone.parent_index == -1:
                root_nodes.append(i)
        
        gltf["scenes"][0]["nodes"] = root_nodes
        
        # Write as GLB
        json_str = json.dumps(gltf, separators=(',', ':'))
        json_bytes = json_str.encode('utf-8')
        
        # Pad to 4-byte alignment
        while len(json_bytes) % 4 != 0:
            json_bytes += b' '
        
        # GLB structure
        with open(file_path, 'wb') as f:
            # Header
            f.write(b'glTF')  # Magic
            f.write(struct.pack('<I', 2))  # Version
            f.write(struct.pack('<I', 12 + 8 + len(json_bytes)))  # Total length
            
            # JSON chunk
            f.write(struct.pack('<I', len(json_bytes)))  # Chunk length
            f.write(b'JSON')  # Chunk type
            f.write(json_bytes)  # Chunk data
    
    @staticmethod
    def _euler_to_quaternion(rx: float, ry: float, rz: float) -> List[float]:
        """Convert Euler angles (radians) to quaternion [x, y, z, w]"""
        # Using XYZ rotation order
        cx = math.cos(rx / 2)
        sx = math.sin(rx / 2)
        cy = math.cos(ry / 2)
        sy = math.sin(ry / 2)
        cz = math.cos(rz / 2)
        sz = math.sin(rz / 2)
        
        w = cx * cy * cz + sx * sy * sz
        x = sx * cy * cz - cx * sy * sz
        y = cx * sy * cz + sx * cy * sz
        z = cx * cy * sz - sx * sy * cz
        
        return [x, y, z, w]
