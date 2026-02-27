"""
TriangleConverter - 1:1 Port from C# HSDRawViewer/Tools/TriangleConverter.cs

Direct line-by-line port of primitive conversion utilities.
Converts quads and triangle strips to triangle lists.
"""

from typing import List, TypeVar

# Support both module and standalone usage
try:
    from .gx_11 import GX_Vertex
except ImportError:
    from gx_11 import GX_Vertex

T = TypeVar('T')


class TriangleConverter:
    """Direct port of TriangleConverter class"""
    
    @staticmethod
    def quad_to_list(input_verts: List[GX_Vertex]) -> List[GX_Vertex]:
        """
        Direct port of QuadToList.
        Converts a list of quads into triangles.
        """
        output = []
        
        for i in range(0, len(input_verts), 4):
            if i + 3 < len(input_verts):
                output.append(input_verts[i])
                output.append(input_verts[i + 1])
                output.append(input_verts[i + 2])
                
                output.append(input_verts[i + 2])
                output.append(input_verts[i + 3])
                output.append(input_verts[i])
        
        return output
    
    @staticmethod
    def strip_to_list(input_verts: List[GX_Vertex]) -> List[GX_Vertex]:
        """
        Direct port of StripToList.
        Converts a list of triangle strips into triangles.
        """
        output = []
        
        for index in range(2, len(input_verts)):
            is_even = (index % 2) != 1
            
            vert1 = input_verts[index - 2]
            vert2 = input_verts[index] if is_even else input_verts[index - 1]
            vert3 = input_verts[index - 1] if is_even else input_verts[index]
            
            output.append(vert3)
            output.append(vert2)
            output.append(vert1)
        
        return output
    
    @staticmethod
    def quad_to_list_generic(vertices: List[T]) -> List[T]:
        """
        Generic version of QuadToList.
        Converts a list of quads into triangles.
        """
        out_vertices = []
        
        for index in range(0, len(vertices), 4):
            if index + 3 < len(vertices):
                out_vertices.append(vertices[index])
                out_vertices.append(vertices[index + 1])
                out_vertices.append(vertices[index + 2])
                out_vertices.append(vertices[index + 1])
                out_vertices.append(vertices[index + 3])
                out_vertices.append(vertices[index + 2])
        
        return out_vertices


__all__ = ['TriangleConverter']
