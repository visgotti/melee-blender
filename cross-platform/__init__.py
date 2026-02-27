# Melee Blender Export - Cross-Platform Module
"""
Cross-platform Python implementation for extracting and converting
character models and animations.

This module replaces the Windows-only C# tools with pure Python implementations
that work on macOS, Linux, and Windows.

The HSD parsing is a 1:1 port of the C# HSDLib library:
https://github.com/Ploaj/HSDLib

The IONET library is a 1:1 port for model I/O:
https://github.com/Ploaj/IONET
"""

# ISO extraction
from .iso_extractor import ISOExtractor

# HSD Raw library (1:1 port of HSDLib)
from .hsd_raw import (
    HSDRawFile,
    HSDStruct,
    HSDAccessor,
    HSDJOBJ,
    HSDFigaTree,
    HSDTrack,
    FOBJKey,
    FOBJPlayer,
    FOBJFrameDecoder,
    JointTrackType,
    GXInterpolationType,
    GXAnimDataFormat,
    BinaryReaderExt,
    HSDMatrix4x3,
    HSDRootNode,
)

# GX Graphics System (1:1 port)
from .gx_11 import (
    GXPrimitiveType, GXAttribName, GXAttribType,
    GXCompCnt, GXCompType, GXCompTypeClr,
    GXTexFmt, GXTlutFmt, GXWrapMode, GXTexFilter,
    GXVector2, GXVector3, GXVector4, GXColor4,
    GX_Vertex, GX_Attribute, GX_PrimitiveGroup, GX_DisplayList,
)

# HSD Mesh Objects (1:1 port)
from .hsd_mesh_11 import (
    POBJ_FLAG, RENDER_MODE, TOBJ_FLAGS,
    HSD_Envelope, HSD_TOBJ, HSD_MOBJ, HSD_POBJ, HSD_DOBJ,
)

# Vertex Processing (1:1 port)
from .gx_vertex_accessor import GX_VertexAccessor
from .triangle_converter import TriangleConverter

# Texture/Image Converter (1:1 port of GXImageConverter.cs)
from .gx_image_converter import (
    GXImageConverter,
    CMPREncode,
    add_padding,
    swap16,
    swap32,
    uint_array_to_byte_array,
    byte_array_to_uint_array,
)

# IONET Model I/O (1:1 port)
from .ionet_11 import (
    Vector3, Vector4, Matrix4x4, MathExt,
    IOBone, IOSkeleton, IOScene, IOModel,
    IOMesh, IOPolygon, IOVertex, IOEnvelope, IOBoneWeight,
    IOMaterial, IOTexture,
    SMDExporter, ColladaExporter, GLBExporter,
)

# Model Exporter (1:1 port of ModelExporter.cs)
from .model_exporter_11 import (
    ModelExporter as FullModelExporter,
    ModelExportSettings,
    JointMap,
    JOBJ_FLAG,
)

# Fighter animation manager (port of FighterAJManager.cs)
from .fighter_aj_manager import FighterAJManager, AnimationIndexingData

# Maya animation exporter (port of MayaAnimExporter.cs)
from .maya_anim_exporter import MayaAnimExporter

# SBM Fighter Data (1:1 port for action table lookup)
from .sbm_fighter_data import SBM_FighterData, SBM_FighterActionTable, SBM_FighterAction

# Legacy model exporter (skeleton only)
from .model_exporter import ModelExporter, Skeleton, Bone

# Legacy HSD exporter (deprecated, use hsd_raw instead)
from .hsd_exporter import HSDExporter, HSDReader

# Main pipeline
from .melee_exporter import MeleeExporter

# CLI (Legacy)
from .hsd_export_cli import HSDExportCLI

# CLI (Full 1:1 port)
from .hsd_export_cli_11 import HSDExportCLI11
from .hsd_export_cli import HSDExportCLI

__all__ = [
    # ISO
    'ISOExtractor',
    
    # HSD Raw (1:1 port)
    'HSDRawFile',
    'HSDStruct',
    'HSDAccessor',
    'HSDJOBJ',
    'HSDFigaTree',
    'HSDTrack',
    'FOBJKey',
    'FOBJPlayer',
    'FOBJFrameDecoder',
    'JointTrackType',
    'GXInterpolationType',
    'GXAnimDataFormat',
    'BinaryReaderExt',
    'HSDMatrix4x3',
    'HSDRootNode',
    
    # GX Graphics (1:1 port)
    'GXPrimitiveType', 'GXAttribName', 'GXAttribType',
    'GXCompCnt', 'GXCompType', 'GXCompTypeClr',
    'GXTexFmt', 'GXTlutFmt', 'GXWrapMode', 'GXTexFilter',
    'GXVector2', 'GXVector3', 'GXVector4', 'GXColor4',
    'GX_Vertex', 'GX_Attribute', 'GX_PrimitiveGroup', 'GX_DisplayList',
    
    # HSD Mesh (1:1 port)
    'POBJ_FLAG', 'RENDER_MODE', 'TOBJ_FLAGS',
    'HSD_Envelope', 'HSD_TOBJ', 'HSD_MOBJ', 'HSD_POBJ', 'HSD_DOBJ',
    
    # Vertex Processing (1:1 port)
    'GX_VertexAccessor', 'TriangleConverter',
    
    # Texture/Image Converter (1:1 port)
    'GXImageConverter', 'CMPREncode',
    'add_padding', 'swap16', 'swap32',
    'uint_array_to_byte_array', 'byte_array_to_uint_array',
    
    # IONET (1:1 port)
    'Vector3', 'Vector4', 'Matrix4x4', 'MathExt',
    'IOBone', 'IOSkeleton', 'IOScene', 'IOModel',
    'IOMesh', 'IOPolygon', 'IOVertex', 'IOEnvelope', 'IOBoneWeight',
    'IOMaterial', 'IOTexture',
    'SMDExporter', 'ColladaExporter', 'GLBExporter',
    
    # Model Export (1:1 port)
    'FullModelExporter', 'ModelExportSettings', 'JointMap', 'JOBJ_FLAG',
    
    # Animation
    'FighterAJManager',
    'AnimationIndexingData',
    'MayaAnimExporter',
    
    # Fighter Data (1:1 port)
    'SBM_FighterData',
    'SBM_FighterActionTable',
    'SBM_FighterAction',
    
    # Legacy Model
    'ModelExporter',
    'Skeleton',
    'Bone',
    
    # Legacy
    'HSDExporter', 
    'HSDReader',
    
    # Pipeline
    'MeleeExporter',
    'HSDExportCLI',
    'HSDExportCLI11',
]

__version__ = '2.2.0'  # Full pipeline parity with Windows tools
