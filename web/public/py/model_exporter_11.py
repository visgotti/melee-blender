"""
ModelExporter - 1:1 Port from C# HSDRawViewer/Converters/ModelExporter.cs

Direct line-by-line port of the model export system.
This exports HSD_JOBJ hierarchies to IONET format (DAE, GLB, etc.).
"""

import math
import os
from typing import List, Dict, Optional, Tuple, Any, Set
from dataclasses import dataclass, field

# Support both module and standalone usage
try:
    from .gx_11 import (
        GXAttribName, GXPrimitiveType, GX_DisplayList, GX_PrimitiveGroup, 
        GX_Vertex, GXVector2, GXVector3
    )
    from .gx_vertex_accessor import GX_VertexAccessor
    from .triangle_converter import TriangleConverter
    from .gx_image_converter import GXImageConverter
    from .hsd_mesh_11 import (
        HSD_DOBJ, HSD_POBJ, HSD_MOBJ, HSD_TOBJ, HSD_Envelope,
        POBJ_FLAG
    )
    from .ionet_11 import (
        IOScene, IOModel, IOMesh, IOPolygon, IOVertex, IOBone, 
        IOBoneWeight, IOMaterial, IOTexture, IOEnvelope,
        Matrix4x4, Vector3, Vector4
    )
except ImportError:
    from gx_11 import (
        GXAttribName, GXPrimitiveType, GX_DisplayList, GX_PrimitiveGroup, 
        GX_Vertex, GXVector2, GXVector3
    )
    from gx_vertex_accessor import GX_VertexAccessor
    from triangle_converter import TriangleConverter
    from gx_image_converter import GXImageConverter
    from hsd_mesh_11 import (
        HSD_DOBJ, HSD_POBJ, HSD_MOBJ, HSD_TOBJ, HSD_Envelope,
        POBJ_FLAG
    )
    from ionet_11 import (
        IOScene, IOModel, IOMesh, IOPolygon, IOVertex, IOBone, 
        IOBoneWeight, IOMaterial, IOTexture, IOEnvelope,
        Matrix4x4, Vector3, Vector4
    )


@dataclass
class ModelExportSettings:
    """Direct port of ModelExportSettings class"""
    directory: str = ""
    optimize: bool = True
    flip_uvs: bool = True
    export_bind_pose: bool = True
    export_mesh: bool = True
    export_textures: bool = True
    export_mobjs: bool = False
    transform_uvs: bool = False
    scale_uvs: bool = False
    export_texture_info: bool = True
    export_model_info_sheet: bool = False


class JointMap:
    """Simple joint name mapping"""
    
    def __init__(self, labels: Dict[int, str] = None):
        self._labels = labels or {}
    
    def __getitem__(self, index: int) -> Optional[str]:
        return self._labels.get(index)


# JOBJ flags needed for export
class JOBJ_FLAG:
    SKELETON = 0x0001
    SKELETON_ROOT = 0x0002
    ENVELOPE_MODEL = 0x0004
    # ... other flags as needed


class ModelExporter:
    """Direct port of ModelExporter class"""
    
    # Static settings (matches C# static properties)
    TransformUVS: bool = False
    ScaleUVs: bool = False
    
    @staticmethod
    def _jobj_key(jobj) -> int:
        """Get consistent key for JOBJ lookup (uses underlying struct id)"""
        return id(jobj._s) if hasattr(jobj, '_s') and jobj._s is not None else id(jobj)
    
    def __init__(self, jobj, settings: ModelExportSettings, joint_map: JointMap = None):
        """
        Direct port of ModelExporter constructor.
        
        Args:
            jobj: Root HSD_JOBJ
            settings: Export settings
            joint_map: Optional joint name mapping
        """
        self._root = jobj
        self._settings = settings
        self._joint_map = joint_map or JointMap()

        # Mirror C# ExportTransformedUVs/ExportScaledUVs properties
        ModelExporter.TransformUVS = settings.transform_uvs
        ModelExporter.ScaleUVs = settings.scale_uvs
        
        self.scene = IOScene()
        self._model = IOModel()
        
        self._jobj_to_bone: Dict[Any, IOBone] = {}
        self._image_to_name: Dict[int, str] = {}
        
        self.scene.models.append(self._model)
        
        # Process skeleton
        root_bone = self._process_joints(jobj, self._joint_map, Matrix4x4.identity())
        self._model.skeleton.root_bones.append(root_bone)
        
        # Process mesh if enabled
        if settings.export_mesh:
            self._process_dobjs()
    
    @staticmethod
    def export_file_to_scene(root_jobj, settings: ModelExportSettings = None, 
                              joint_map: JointMap = None) -> IOScene:
        """
        Helper to export a JOBJ hierarchy to an IOScene.
        """
        if settings is None:
            settings = ModelExportSettings()
        
        exporter = ModelExporter(root_jobj, settings, joint_map)
        return exporter.scene
    
    def _process_joints(self, jobj, joint_map: JointMap, transform: Matrix4x4) -> IOBone:
        """
        Direct port of ProcessJoints.
        Recursively processes JOBJ hierarchy into IOBone hierarchy.
        """
        # Create IOBone
        bone_index = len(self._jobj_to_bone)
        bone_name = joint_map[bone_index]
        if bone_name is None:
            bone_name = f"JOBJ_{bone_index}"
        
        root = IOBone()
        root.name = bone_name
        root.scale = Vector3(jobj.sx, jobj.sy, jobj.sz)
        root.rotation_euler = Vector3(jobj.rx, jobj.ry, jobj.rz)
        root.translation = Vector3(jobj.tx, jobj.ty, jobj.tz)
        
        # Map jobj to bone using underlying struct id for consistency
        # (JOBJ wrappers are recreated on each property access)
        jobj_key = self._jobj_key(jobj)
        self._jobj_to_bone[jobj_key] = root
        
        # Check if name is stored in jobj itself and doesn't have a label
        if joint_map[bone_index] is not None and jobj.class_name:
            root.name = jobj.class_name
        
        # Bind pose from inverse world transform
        if jobj.inverse_world_transform is not None and self._settings.export_bind_pose:
            mat = jobj.inverse_world_transform
            # Create matrix from HSD_Matrix4x3
            inv_world = Matrix4x4(
                mat.m11, mat.m21, mat.m31, 0,
                mat.m12, mat.m22, mat.m32, 0,
                mat.m13, mat.m23, mat.m33, 0,
                mat.m14, mat.m24, mat.m34, 1
            )
            _, inv = Matrix4x4.invert(inv_world)
            _, par_inv = Matrix4x4.invert(transform)
            root.local_transform = inv.multiply(par_inv)
        
        # Update transform
        transform = root.local_transform.multiply(transform) if root.local_transform else transform
        
        # Process children
        for child in jobj.children:
            child_bone = self._process_joints(child, joint_map, transform)
            root.add_child(child_bone)
        
        return root
    
    def _generate_hash32(self, struct_data) -> int:
        """Direct port of GenerateHash32 - FNV-1a hash"""
        FNV_OFFSET_BASIS = 0x811C9DC5
        FNV_PRIME = 0x01000193
        
        hash_val = FNV_OFFSET_BASIS
        
        for byte in self._enumerate_structs(struct_data):
            hash_val ^= byte
            hash_val = (hash_val * FNV_PRIME) & 0xFFFFFFFF
        
        return hash_val
    
    def _enumerate_structs(self, struct_data, visited: Set = None) -> bytes:
        """Helper to enumerate all struct data for hashing (1:1 with C# behavior)"""
        if struct_data is None:
            return b''
        
        result = struct_data.get_data() if hasattr(struct_data, 'get_data') else b''
        
        # Recursively gather reference data (no de-dupe, matches C#)
        if hasattr(struct_data, 'references'):
            for ref in struct_data.references.values():
                result += self._enumerate_structs(ref, visited)
        
        return result
    
    def _process_dobjs(self):
        """
        Direct port of ProcessDOBJs.
        Processes all display objects in the JOBJ hierarchy.
        """
        j_index = 0
        
        for j in self._root.tree_list:
            d_index = 0
            
            if j.dobj is not None:
                for dobj in j.dobj.list:
                    # Create mesh
                    mesh = IOMesh()
                    mesh.name = f"Joint_{j_index}_Object_{d_index}"
                    
                    reflective = False
                    single = (j != self._root)
                    
                    if dobj.class_name:
                        mesh.name = dobj.class_name
                    
                    # Process and export material
                    mat_name = f"Material_{self._generate_hash32(dobj.mobj._s if dobj.mobj else None):08X}"
                    
                    if not any(m.name == mat_name for m in self.scene.materials):
                        m = IOMaterial()
                        m.name = mat_name
                        
                        if dobj.mobj and dobj.mobj.material:
                            mat = dobj.mobj.material
                            m.ambient_color = Vector4(
                                mat.amb_r / 255.0,
                                mat.amb_g / 255.0,
                                mat.amb_b / 255.0,
                                mat.amb_a / 255.0
                            )
                            m.diffuse_color = Vector4(
                                mat.dif_r / 255.0,
                                mat.dif_g / 255.0,
                                mat.dif_b / 255.0,
                                mat.dif_a / 255.0
                            )
                            m.specular_color = Vector4(
                                mat.spc_r / 255.0,
                                mat.spc_g / 255.0,
                                mat.spc_b / 255.0,
                                mat.spc_a / 255.0
                            )
                            m.shininess = mat.shininess
                            m.alpha = mat.alpha
                        
                        # Process textures
                        if dobj.mobj and dobj.mobj.textures:
                            for t in dobj.mobj.textures.list:
                                if (t.image_data and t.image_data.image_data and 
                                    id(t.image_data.image_data) not in self._image_to_name):
                                    
                                    name = f"Texture_{len(self._image_to_name)}_{t.image_data.format.name}"
                                    if GXImageConverter.is_paletted_format(t.image_data.format):
                                        name += f"_{t.tlut_data.format.name}"
                                    self._image_to_name[id(t.image_data.image_data)] = name
                                    
                                    # Export texture to PNG file (Direct port of C# logic)
                                    if self._settings.export_textures:
                                        texture_path = os.path.join(self._settings.directory, name + ".png")
                                        t.save_image_png(texture_path)
                                
                                if t.diffuse_lightmap and dobj.mobj.textures.image_data:
                                    img_data = dobj.mobj.textures.image_data.image_data
                                    img_key = id(img_data) if img_data is not None else None
                                    if img_key in self._image_to_name:
                                        m.diffuse_map = IOTexture()
                                        m.diffuse_map.name = self._image_to_name[img_key]
                                        m.diffuse_map.file_path = self._image_to_name[img_key] + ".png"
                                
                                if t.specular_lightmap and dobj.mobj.textures.image_data:
                                    img_data = dobj.mobj.textures.image_data.image_data
                                    img_key = id(img_data) if img_data is not None else None
                                    if img_key in self._image_to_name:
                                        m.specular_map = IOTexture()
                                        m.specular_map.name = self._image_to_name[img_key]
                                        m.specular_map.file_path = self._image_to_name[img_key] + ".png"
                        
                        self.scene.materials.append(m)
                    
                    # Additional attributes
                    if single:
                        mesh.name += "_SINGLE"
                    if reflective:
                        mesh.name += "_REFLECTIVE"
                    
                    # Process polygons
                    if dobj.pobj is not None:
                        for pobj in dobj.pobj.list:
                            if pobj.has_attribute(GXAttribName.GX_TEX_MTX_ARRAY):
                                reflective = True
                            
                            if pobj.has_attribute(GXAttribName.GX_VA_PNMTXIDX):
                                single = False
                            
                            poly = self._process_pobj(
                                pobj, j, pobj.single_bound_jobj, 
                                dobj.mobj, mesh, self._root
                            )
                            poly.material_name = mat_name
                            mesh.polygons.append(poly)
                    
                    # Done
                    self._model.meshes.append(mesh)
                    d_index += 1
            
            j_index += 1
    
    def _process_pobj(self, pobj: HSD_POBJ, parent, single_bind, 
                      mobj: HSD_MOBJ, mesh: IOMesh, root) -> IOPolygon:
        """
        Direct port of ProcessPOBJ.
        Processes a single polygon object.
        """
        poly = IOPolygon()
        
        dl = pobj.to_display_list()
        envelopes = pobj.envelope_weights
        
        # Get parent transform
        parent_transform = Matrix4x4.identity()
        parent_key = self._jobj_key(parent) if parent is not None else None
        if parent_key is not None and parent_key in self._jobj_to_bone:
            parent_transform = self._jobj_to_bone[parent_key].world_transform
        
        # Get single bind transform
        single_bind_transform = Matrix4x4.identity()
        single_bind_key = self._jobj_key(single_bind) if single_bind is not None else None
        if single_bind_key is not None and single_bind_key in self._jobj_to_bone:
            single_bind_transform = self._jobj_to_bone[single_bind_key].world_transform
        
        # Get decoded vertices
        vertices = GX_VertexAccessor.get_decoded_vertices(dl, pobj)
        
        offset = 0
        for prim in dl.Primitives:
            # Get vertices for this primitive
            count = prim.Count
            verts = vertices[offset:offset + count]
            offset += count
            
            # Convert primitive type to triangle list
            if prim.PrimitiveType == GXPrimitiveType.Quads:
                verts = TriangleConverter.quad_to_list(verts)
            elif prim.PrimitiveType == GXPrimitiveType.TriangleStrip:
                verts = TriangleConverter.strip_to_list(verts)
            elif prim.PrimitiveType == GXPrimitiveType.Triangles:
                pass  # Already triangles
            else:
                print(f"Unhandled primitive type: {prim.PrimitiveType}")
                continue
            
            for v in verts:
                # Add index (note: typo 'indicies' matches original C# code)
                poly.indicies.append(len(mesh.vertices))
                
                vertex = IOVertex()
                mesh.vertices.append(vertex)
                
                # Joint parented fake rigging
                parent_flags = parent.flags if hasattr(parent, 'flags') else 0
                # Use struct-based key comparison instead of object identity
                root_key = self._jobj_key(self._root) if self._root else None
                if (parent is not None and parent_key != root_key and 
                    not (parent_flags & JOBJ_FLAG.ENVELOPE_MODEL) and 
                    parent_key in self._jobj_to_bone):
                    
                    weight = IOBoneWeight()
                    weight.bone_name = self._jobj_to_bone[parent_key].name
                    weight.weight = 1.0
                    vertex.envelope.weights.append(weight)
                
                # Single bind rigging
                if single_bind_key is not None and single_bind_key in self._jobj_to_bone:
                    weight = IOBoneWeight()
                    weight.bone_name = self._jobj_to_bone[single_bind_key].name
                    weight.weight = 1.0
                    vertex.envelope.weights.append(weight)
                
                # Process attributes
                single_matrix = Matrix4x4.identity()
                has_envelopes = pobj.has_attribute(GXAttribName.GX_VA_PNMTXIDX)
                
                for attr in pobj.to_gx_attributes():
                    attr_name = attr.AttributeName
                    
                    if attr_name == GXAttribName.GX_VA_PNMTXIDX:
                        if (pobj.flags & POBJ_FLAG.UNKNOWN2) != 0:
                            en = v.PNMTXIDX // 3
                            bone = self._jobj_to_bone.get(parent_key)
                            if en == 1 and root is not None:
                                # Find parent of current parent using struct-based comparison
                                for potential_parent in root.tree_list:
                                    # Compare struct keys, not object identity
                                    for child in potential_parent.children:
                                        if self._jobj_key(child) == parent_key:
                                            pp_key = self._jobj_key(potential_parent)
                                            bone = self._jobj_to_bone.get(pp_key)
                                            break
                                    else:
                                        continue
                                    break  # Found it
                            
                            if bone:
                                vertex.envelope.weights.clear()
                                weight = IOBoneWeight()
                                weight.bone_name = bone.name
                                weight.weight = 1.0
                                vertex.envelope.weights.append(weight)
                                single_matrix = bone.world_transform
                        else:
                            if envelopes and v.PNMTXIDX // 3 < len(envelopes):
                                en = envelopes[v.PNMTXIDX // 3]
                                for w_idx in range(en.envelope_count):
                                    jobj_ref = en.get_jobj_at(w_idx)
                                    weight = IOBoneWeight()
                                    
                                    jobj_ref_key = self._jobj_key(jobj_ref) if jobj_ref else None
                                    if jobj_ref_key and jobj_ref_key in self._jobj_to_bone:
                                        weight.bone_name = self._jobj_to_bone[jobj_ref_key].name
                                    else:
                                        weight.bone_name = "JOBJ_0"
                                    
                                    weight.weight = en.get_weight_at(w_idx)
                                    vertex.envelope.weights.append(weight)
                                
                                # Single matrix for weight=1 case
                                if (en.envelope_count > 0 and 
                                    en.get_weight_at(0) == 1.0):
                                    jobj_ref = en.get_jobj_at(0)
                                    jobj_ref_key = self._jobj_key(jobj_ref) if jobj_ref else None
                                    if jobj_ref_key and jobj_ref_key in self._jobj_to_bone:
                                        single_matrix = self._jobj_to_bone[jobj_ref_key].world_transform
                                    else:
                                        single_matrix = parent_transform
                                else:
                                    single_matrix = parent_transform
                    
                    elif attr_name == GXAttribName.GX_VA_POS:
                        vec = Vector3(v.POS.X, v.POS.Y, v.POS.Z)
                        
                        if (not ((pobj.flags & POBJ_FLAG.SHAPESET_AVERAGE) != 0) and 
                            not has_envelopes):
                            vec = vec.transform(parent_transform)
                        
                        parent_flags = parent.flags if hasattr(parent, 'flags') else 0
                        if ((parent_flags & JOBJ_FLAG.SKELETON) or
                            (parent_flags & JOBJ_FLAG.SKELETON_ROOT) or
                            (pobj.flags & POBJ_FLAG.UNKNOWN2) != 0):
                            vec = vec.transform(single_matrix)
                        
                        vec = vec.transform(single_bind_transform)
                        vertex.position = vec
                    
                    elif attr_name == GXAttribName.GX_VA_NRM:
                        vec = Vector3(v.NRM.X, v.NRM.Y, v.NRM.Z)
                        
                        if (not ((pobj.flags & POBJ_FLAG.SHAPESET_AVERAGE) != 0) and 
                            not has_envelopes):
                            vec = vec.transform_normal(parent_transform)
                        
                        parent_flags = parent.flags if hasattr(parent, 'flags') else 0
                        if ((parent_flags & JOBJ_FLAG.SKELETON) or
                            (parent_flags & JOBJ_FLAG.SKELETON_ROOT) or
                            (pobj.flags & POBJ_FLAG.UNKNOWN2) != 0):
                            vec = vec.transform_normal(single_matrix)
                        
                        vec = vec.transform_normal(single_bind_transform)
                        vertex.normal = vec.normalize()
                    
                    elif attr_name == GXAttribName.GX_VA_CLR0:
                        vertex.set_color(v.CLR0.R, v.CLR0.G, v.CLR0.B, v.CLR0.A, 0)
                    
                    elif attr_name == GXAttribName.GX_VA_CLR1:
                        vertex.set_color(v.CLR1.R, v.CLR1.G, v.CLR1.B, v.CLR1.A, 1)
                    
                    elif attr_name == GXAttribName.GX_VA_TEX0:
                        uv = self._process_uv_transform(v.TEX0, mobj, 0)
                        vertex.set_uv(uv.x, uv.y, 0)
                    
                    elif attr_name == GXAttribName.GX_VA_TEX1:
                        uv = self._process_uv_transform(v.TEX1, mobj, 1)
                        vertex.set_uv(uv.x, uv.y, 1)
                    
                    elif attr_name == GXAttribName.GX_VA_TEX2:
                        uv = self._process_uv_transform(v.TEX2, mobj, 2)
                        vertex.set_uv(uv.x, uv.y, 2)
                    
                    elif attr_name == GXAttribName.GX_VA_TEX3:
                        uv = self._process_uv_transform(v.TEX3, mobj, 3)
                        vertex.set_uv(uv.x, uv.y, 3)
                    
                    elif attr_name == GXAttribName.GX_VA_TEX4:
                        uv = self._process_uv_transform(v.TEX4, mobj, 4)
                        vertex.set_uv(uv.x, uv.y, 4)
                    
                    elif attr_name == GXAttribName.GX_VA_TEX5:
                        uv = self._process_uv_transform(v.TEX5, mobj, 5)
                        vertex.set_uv(uv.x, uv.y, 5)
                    
                    elif attr_name == GXAttribName.GX_VA_TEX6:
                        uv = self._process_uv_transform(v.TEX6, mobj, 6)
                        vertex.set_uv(uv.x, uv.y, 6)
                    
                    elif attr_name == GXAttribName.GX_VA_TEX7:
                        uv = self._process_uv_transform(v.TEX7, mobj, 7)
                        vertex.set_uv(uv.x, uv.y, 7)
        
        return poly
    
    def _process_uv_transform(self, gv_vec: GXVector2, mobj: HSD_MOBJ, tex_index: int) -> Vector3:
        """
        Direct port of ProcessUVTransform.
        Applies texture transformation to UV coordinates.
        """
        if mobj is None or mobj.textures is None:
            return Vector3(gv_vec.X, gv_vec.Y, 1.0)
        
        tex_list = mobj.textures.list
        if tex_index >= len(tex_list):
            return Vector3(gv_vec.X, gv_vec.Y, 1.0)
        
        tex = tex_list[tex_index]
        uv = Vector3(gv_vec.X, gv_vec.Y, 0.0)
        
        if ModelExporter.TransformUVS:
            # Create transform matrix
            scale = Matrix4x4.create_scale(Vector3(tex.sx, tex.sy, tex.sz))
            rotation = Matrix4x4.create_from_euler(tex.rx, tex.ry, tex.rz)
            translation = Matrix4x4.create_translation(Vector3(tex.tx, tex.ty, tex.tz))
            
            transform = scale.multiply(rotation).multiply(translation)
            success, transform = Matrix4x4.invert(transform)
            
            uv = uv.transform(transform)
        
        if ModelExporter.ScaleUVs:
            uv.x *= tex.repeat_s
            uv.y *= tex.repeat_t
        
        return Vector3(uv.x, uv.y, 1.0)


__all__ = ['ModelExporter', 'ModelExportSettings', 'JointMap', 'JOBJ_FLAG']
