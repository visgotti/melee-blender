"""
GX_VertexAccessor - 1:1 Port from C# HSDRaw/Tools/GX_VertexAccessor.cs

Direct line-by-line port of the vertex decoding system.
This is the critical piece that extracts mesh vertex data from display lists.
"""

from typing import List, TYPE_CHECKING
from dataclasses import dataclass

# Support both module and standalone usage
try:
    from .gx_11 import (
        GXAttribName, GXAttribType, GX_Attribute, GX_DisplayList, 
        GX_PrimitiveGroup, GX_IndexGroup, GX_Vertex, GX_Shape,
        GXVector2, GXVector3, GXColor4
    )
except ImportError:
    from gx_11 import (
        GXAttribName, GXAttribType, GX_Attribute, GX_DisplayList, 
        GX_PrimitiveGroup, GX_IndexGroup, GX_Vertex, GX_Shape,
        GXVector2, GXVector3, GXColor4
    )

if TYPE_CHECKING:
    try:
        from .hsd_mesh_11 import HSD_POBJ
    except ImportError:
        from hsd_mesh_11 import HSD_POBJ


class GX_VertexAccessor:
    """Direct port of GX_VertexAccessor class"""
    
    @staticmethod
    def get_shape_set(display_list: GX_DisplayList, polygon: 'HSD_POBJ', shapeset: int) -> List[GX_Shape]:
        """
        Direct port of GetShapeSet.
        Reads the vertex buffer into shape format.
        """
        vertices = []
        
        for pg in display_list.Primitives:
            verts = GX_VertexAccessor._get_decoded_vertices_prim(
                pg, display_list.Attributes, polygon, shapeset
            )
            for gv in verts:
                vertices.append(GX_Shape(POS=gv.POS, NRM=gv.NRM))
        
        return vertices
    
    @staticmethod
    def get_decoded_vertices(display_list: GX_DisplayList, polygon: 'HSD_POBJ') -> List[GX_Vertex]:
        """
        Direct port of GetDecodedVertices (public overload).
        Reads the vertex buffer into a more accessible format.
        """
        vertices = []
        
        for pg in display_list.Primitives:
            verts = GX_VertexAccessor._get_decoded_vertices_prim(
                pg, display_list.Attributes, polygon, 0
            )
            vertices.extend(verts)
        
        return vertices
    
    @staticmethod
    def _get_decoded_vertices_prim(
        primitive_group: GX_PrimitiveGroup,
        attributes: List[GX_Attribute],
        polygon: 'HSD_POBJ',
        shapeset: int
    ) -> List[GX_Vertex]:
        """
        Direct port of GetDecodedVertices (private overload).
        Decodes vertices from a single primitive group.
        """
        vertices = []
        
        for ig in primitive_group.Indices:
            vertex = GX_Vertex()
            
            for i, attribute in enumerate(attributes):
                index = ig.Indices[i]
                f = [0.0, 0.0, 0.0, 0.0]
                
                # Check if index is in range of buffer
                if (attribute.AttributeType != GXAttribType.GX_DIRECT and
                    attribute.Buffer is not None and
                    index >= attribute.Count):
                    # Warning: Attribute index out of range
                    continue
                
                # Check if data is direct
                if attribute.AttributeType != GXAttribType.GX_DIRECT:
                    f = attribute.get_decoded_data_at(index)
                
                attr_name = attribute.AttributeName
                
                if attr_name == GXAttribName.GX_VA_NULL:
                    pass
                
                elif attr_name == GXAttribName.GX_VA_PNMTXIDX:
                    if attribute.AttributeType == GXAttribType.GX_DIRECT:
                        vertex.PNMTXIDX = index
                
                elif attr_name == GXAttribName.GX_VA_TEX0MTXIDX:
                    if attribute.AttributeType == GXAttribType.GX_DIRECT:
                        vertex.TEX0MTXIDX = index
                
                elif attr_name == GXAttribName.GX_VA_TEX1MTXIDX:
                    if attribute.AttributeType == GXAttribType.GX_DIRECT:
                        vertex.TEX1MTXIDX = index
                
                elif attr_name == GXAttribName.GX_VA_POS:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        if polygon.shape_set is not None:
                            ss = polygon.shape_set.vertex_indices[shapeset]
                            f = attribute.get_decoded_data_at(ss[index])
                        
                        if len(f) > 0:
                            vertex.POS.X = f[0]
                        if len(f) > 1:
                            vertex.POS.Y = f[1]
                        if len(f) > 2:
                            vertex.POS.Z = f[2]
                
                elif attr_name == GXAttribName.GX_VA_NRM:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        if polygon.shape_set is not None:
                            ss = polygon.shape_set.normal_indices[shapeset]
                            f = attribute.get_decoded_data_at(ss[index])
                        
                        vertex.NRM.X = f[0]
                        vertex.NRM.Y = f[1]
                        vertex.NRM.Z = f[2]
                
                elif attr_name == GXAttribName.GX_VA_NBT:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        vertex.NRM.X = f[0]
                        vertex.NRM.Y = f[1]
                        vertex.NRM.Z = f[2]
                        vertex.BITAN.X = f[3]
                        vertex.BITAN.Y = f[4]
                        vertex.BITAN.Z = f[5]
                        vertex.TAN.X = f[6]
                        vertex.TAN.Y = f[7]
                        vertex.TAN.Z = f[8]
                
                elif attr_name == GXAttribName.GX_VA_TEX0:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        vertex.TEX0.X = f[0]
                        vertex.TEX0.Y = f[1]
                
                elif attr_name == GXAttribName.GX_VA_TEX1:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        vertex.TEX1.X = f[0]
                        vertex.TEX1.Y = f[1]
                
                elif attr_name == GXAttribName.GX_VA_TEX2:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        vertex.TEX2.X = f[0]
                        vertex.TEX2.Y = f[1]
                
                elif attr_name == GXAttribName.GX_VA_TEX3:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        vertex.TEX3.X = f[0]
                        vertex.TEX3.Y = f[1]
                
                elif attr_name == GXAttribName.GX_VA_TEX4:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        vertex.TEX4.X = f[0]
                        vertex.TEX4.Y = f[1]
                
                elif attr_name == GXAttribName.GX_VA_TEX5:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        vertex.TEX5.X = f[0]
                        vertex.TEX5.Y = f[1]
                
                elif attr_name == GXAttribName.GX_VA_TEX6:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        vertex.TEX6.X = f[0]
                        vertex.TEX6.Y = f[1]
                
                elif attr_name == GXAttribName.GX_VA_TEX7:
                    if attribute.AttributeType != GXAttribType.GX_DIRECT:
                        vertex.TEX7.X = f[0]
                        vertex.TEX7.Y = f[1]
                
                elif attr_name == GXAttribName.GX_VA_CLR0:
                    if attribute.AttributeType == GXAttribType.GX_DIRECT:
                        if ig.Clr0 is not None:
                            vertex.CLR0.R = ig.Clr0[0] / 255.0
                            vertex.CLR0.G = ig.Clr0[1] / 255.0
                            vertex.CLR0.B = ig.Clr0[2] / 255.0
                            vertex.CLR0.A = ig.Clr0[3] / 255.0
                    else:
                        vertex.CLR0.R = f[0]
                        vertex.CLR0.G = f[1]
                        vertex.CLR0.B = f[2]
                        vertex.CLR0.A = f[3]
                
                elif attr_name == GXAttribName.GX_VA_CLR1:
                    if attribute.AttributeType == GXAttribType.GX_DIRECT:
                        if ig.Clr1 is not None:
                            vertex.CLR1.R = ig.Clr1[0] / 255.0
                            vertex.CLR1.G = ig.Clr1[1] / 255.0
                            vertex.CLR1.B = ig.Clr1[2] / 255.0
                            vertex.CLR1.A = ig.Clr1[3] / 255.0
                    else:
                        vertex.CLR1.R = f[0]
                        vertex.CLR1.G = f[1]
                        vertex.CLR1.B = f[2]
                        vertex.CLR1.A = f[3]
                
                else:
                    # To be implemented: other attribute types
                    pass
            
            vertices.append(vertex)
        
        return vertices


__all__ = ['GX_VertexAccessor']
