"""
HSD Common Objects - 1:1 Port from C# HSDRaw/Common

Direct line-by-line port of HSD_DOBJ, HSD_POBJ, HSD_MOBJ, HSD_TOBJ, HSD_Envelope.
This includes all mesh, material, and texture data structures.
"""

import struct
from enum import IntEnum, IntFlag
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Any, Dict, TYPE_CHECKING
import io
import os

if TYPE_CHECKING:
    try:
        from .hsd_raw import HSDStruct, HSDAccessor
    except ImportError:
        from hsd_raw import HSDStruct, HSDAccessor

# Support both module and standalone usage
try:
    from .gx_image_converter import GXImageConverter
    from .gx_11 import (
        GXAttribName, GXAttribType, GXCompCnt, GXCompType, GXCompTypeClr,
        GXTexFmt, GXTlutFmt, GXWrapMode, GXTexFilter, GXTexMapID, GXTexGenSrc,
        GXBlendMode, GXBlendFactor, GXLogicOp, GXCompareType, GXAlphaOp, GXAnisotropy,
        GX_Attribute, GX_DisplayList, GX_PrimitiveGroup, GX_Vertex, GXVector2, GXVector3, GXColor4
    )
except ImportError:
    from gx_image_converter import GXImageConverter
    from gx_11 import (
        GXAttribName, GXAttribType, GXCompCnt, GXCompType, GXCompTypeClr,
        GXTexFmt, GXTlutFmt, GXWrapMode, GXTexFilter, GXTexMapID, GXTexGenSrc,
        GXBlendMode, GXBlendFactor, GXLogicOp, GXCompareType, GXAlphaOp, GXAnisotropy,
        GX_Attribute, GX_DisplayList, GX_PrimitiveGroup, GX_Vertex, GXVector2, GXVector3, GXColor4
    )


# ============================================================================
# HSD_POBJ.cs FLAGS - 1:1 Port
# ============================================================================

class POBJ_FLAG(IntFlag):
    """Direct port of POBJ_FLAG enum"""
    SHAPESET_AVERAGE = (1 << 0)
    SHAPESET_ADDITIVE = (1 << 1)
    UNKNOWN2 = (1 << 2)
    ANIM = (1 << 3)
    SHAPEANIM = (1 << 12)
    ENVELOPE = (1 << 13)
    CULLBACK = (1 << 14)
    CULLFRONT = (1 << 15)


# ============================================================================
# HSD_MOBJ.cs FLAGS - 1:1 Port
# ============================================================================

class RENDER_MODE(IntFlag):
    """Direct port of RENDER_MODE enum"""
    CONSTANT = (1 << 0)
    VERTEX = (1 << 1)
    BOTH = CONSTANT | VERTEX
    DIFFUSE = (1 << 2)
    SPECULAR = (1 << 3)
    TEX0 = (1 << 4)
    TEX1 = (1 << 5)
    TEX2 = (1 << 6)
    TEX3 = (1 << 7)
    TEX4 = (1 << 8)
    TEX5 = (1 << 9)
    TEX6 = (1 << 10)
    TEX7 = (1 << 11)
    TOON = (1 << 12)
    ALPHA_MAT = (1 << 13)
    ALPHA_VTX = (2 << 13)
    ALPHA_BOTH = (3 << 13)
    ZOFST = (1 << 24)
    EFFECT = (1 << 25)
    SHADOW = (1 << 26)
    ZMODE_ALWAYS = (1 << 27)
    DF_ALL = (1 << 28)
    NO_ZUPDATE = (1 << 29)
    XLU = (1 << 30)
    USER = (1 << 31)


class PIXEL_PROCESS_ENABLE(IntFlag):
    """Direct port of PIXEL_PROCESS_ENABLE enum"""
    COLOR_UPDATE = (1 << 0)
    ALPHA_UPDATE = (1 << 1)
    DST_ALPHA = (1 << 2)
    BEFORE_TEX = (1 << 3)
    COMPARE = (1 << 4)
    ZUPDATE = (1 << 5)
    DITHER = (1 << 6)


# ============================================================================
# HSD_TOBJ.cs FLAGS - 1:1 Port
# ============================================================================

class TOBJ_FLAGS(IntFlag):
    """Direct port of TOBJ_FLAGS enum"""
    COORD_UV = (0 << 0)
    COORD_REFLECTION = (1 << 0)
    COORD_HILIGHT = (2 << 0)
    COORD_SHADOW = (3 << 0)
    COORD_TOON = (4 << 0)
    COORD_GRADATION = (5 << 0)
    LIGHTMAP_DIFFUSE = (1 << 4)
    LIGHTMAP_SPECULAR = (1 << 5)
    LIGHTMAP_AMBIENT = (1 << 6)
    LIGHTMAP_EXT = (1 << 7)
    LIGHTMAP_SHADOW = (1 << 8)
    COLORMAP_ALPHA_MASK = (1 << 16)
    COLORMAP_RGB_MASK = (2 << 16)
    COLORMAP_BLEND = (3 << 16)
    COLORMAP_MODULATE = (4 << 16)
    COLORMAP_REPLACE = (5 << 16)
    COLORMAP_PASS = (6 << 16)
    COLORMAP_ADD = (7 << 16)
    COLORMAP_SUB = (8 << 16)
    ALPHAMAP_ALPHA_MASK = (1 << 20)
    ALPHAMAP_BLEND = (2 << 20)
    ALPHAMAP_MODULATE = (3 << 20)
    ALPHAMAP_REPLACE = (4 << 20)
    ALPHAMAP_PASS = (5 << 20)
    ALPHAMAP_ADD = (6 << 20)
    ALPHAMAP_SUB = (7 << 20)
    BUMP = (1 << 24)
    MTX_DIRTY = (1 << 31)


class COORD_TYPE(IntEnum):
    """Direct port of COORD_TYPE enum"""
    UV = 0
    REFLECTION = 1
    HILIGHT = 2
    SHADOW = 3
    TOON = 4
    GRADATION = 5


class COLORMAP(IntEnum):
    """Direct port of COLORMAP enum"""
    NONE = 0
    ALPHA_MASK = 1
    RGB_MASK = 2
    BLEND = 3
    MODULATE = 4
    REPLACE = 5
    PASS = 6
    ADD = 7
    SUB = 8


class ALPHAMAP(IntEnum):
    """Direct port of ALPHAMAP enum"""
    NONE = 0
    ALPHA_MASK = 1
    BLEND = 2
    MODULATE = 3
    REPLACE = 4
    PASS = 5
    ADD = 6
    SUB = 7


# ============================================================================
# HSD_Envelope.cs - 1:1 Port
# ============================================================================

class HSD_Envelope:
    """Direct port of HSD_Envelope class"""
    
    def __init__(self, struct_data=None):
        self._s = struct_data
        
    @property
    def envelope_count(self) -> int:
        """Returns number of envelope entries"""
        if self._s is None:
            return 0
        return len(self._s.references)
    
    @property
    def weights(self) -> List[float]:
        """Get all weights"""
        return [self.get_weight_at(i) for i in range(self.envelope_count)]
    
    @property
    def jobjs(self) -> List['HSD_JOBJ']:
        """Get all JOBJs"""
        return [self.get_jobj_at(i) for i in range(self.envelope_count)]
    
    def get_jobj_at(self, index: int) -> Optional['HSD_JOBJ']:
        """Direct port of GetJOBJAt"""
        if self._s is None:
            return None
        offset = 8 * index
        if offset >= self._s.length:
            raise IndexError("JOBJ out of envelope range")
        return self._s.get_reference_as(offset, 'HSD_JOBJ')
    
    def get_weight_at(self, index: int) -> float:
        """Direct port of GetWeightAt"""
        if self._s is None:
            return 0.0
        offset = 8 * index + 4
        if offset + 4 > self._s.length:
            raise IndexError("Weight out of envelope range")
        return self._s.get_float(offset)
    
    def to_list(self) -> List[Tuple['HSD_JOBJ', float]]:
        """Direct port of ToList"""
        return [(self.get_jobj_at(i), self.get_weight_at(i)) 
                for i in range(self.envelope_count)]


# ============================================================================
# HSD_TOBJ.cs - 1:1 Port (Texture Object)
# ============================================================================

class HSD_Image:
    """Direct port of HSD_Image class"""
    TrimmedSize = 0x18
    
    def __init__(self, struct_data=None):
        self._s = struct_data
    
    @property
    def image_data(self) -> Optional[bytes]:
        if self._s is None:
            return None
        return self._s.get_buffer(0x00)
    
    @property
    def width(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_int16(0x04)
    
    @property
    def height(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_int16(0x06)
    
    @property
    def format(self) -> GXTexFmt:
        if self._s is None:
            return GXTexFmt.RGBA8
        return GXTexFmt(self._s.get_int32(0x08))
    
    @property
    def mip_map(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_int32(0x0C)
    
    @property
    def min_lod(self) -> float:
        if self._s is None:
            return 0.0
        return self._s.get_float(0x10)
    
    @property
    def max_lod(self) -> float:
        if self._s is None:
            return 0.0
        return self._s.get_float(0x14)


class HSD_Tlut:
    """Direct port of HSD_Tlut class"""
    TrimmedSize = 0x20
    
    def __init__(self, struct_data=None):
        self._s = struct_data
    
    @property
    def tlut_data(self) -> Optional[bytes]:
        if self._s is None:
            return None
        return self._s.get_buffer(0x00)
    
    @property
    def format(self) -> GXTlutFmt:
        if self._s is None:
            return GXTlutFmt.RGB5A3
        return GXTlutFmt(self._s.get_int32(0x04))
    
    @property
    def gx_tlut(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_int32(0x08)
    
    @property
    def color_count(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_int16(0x0C)


class HSD_TOBJ:
    """Direct port of HSD_TOBJ class (Texture Object)"""
    TrimmedSize = 0x5C
    
    def __init__(self, struct_data=None):
        self._s = struct_data
    
    @property
    def class_name(self) -> Optional[str]:
        if self._s is None:
            return None
        return self._s.get_string(0x00)
    
    @property
    def next(self) -> Optional['HSD_TOBJ']:
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x04)
        if ref_struct is None:
            return None
        return HSD_TOBJ(ref_struct)
    
    @property
    def tex_map_id(self) -> GXTexMapID:
        if self._s is None:
            return GXTexMapID.GX_TEXMAP0
        return GXTexMapID(self._s.get_int32(0x08))
    
    @property
    def gx_tex_gen_src(self) -> GXTexGenSrc:
        if self._s is None:
            return GXTexGenSrc.GX_TG_TEX0
        return GXTexGenSrc(self._s.get_int32(0x0C))
    
    @property
    def rx(self) -> float:
        if self._s is None:
            return 0.0
        return self._s.get_float(0x10)
    
    @property
    def ry(self) -> float:
        if self._s is None:
            return 0.0
        return self._s.get_float(0x14)
    
    @property
    def rz(self) -> float:
        if self._s is None:
            return 0.0
        return self._s.get_float(0x18)
    
    @property
    def sx(self) -> float:
        if self._s is None:
            return 1.0
        return self._s.get_float(0x1C)
    
    @property
    def sy(self) -> float:
        if self._s is None:
            return 1.0
        return self._s.get_float(0x20)
    
    @property
    def sz(self) -> float:
        if self._s is None:
            return 1.0
        return self._s.get_float(0x24)
    
    @property
    def tx(self) -> float:
        if self._s is None:
            return 0.0
        return self._s.get_float(0x28)
    
    @property
    def ty(self) -> float:
        if self._s is None:
            return 0.0
        return self._s.get_float(0x2C)
    
    @property
    def tz(self) -> float:
        if self._s is None:
            return 0.0
        return self._s.get_float(0x30)
    
    @property
    def wrap_s(self) -> GXWrapMode:
        if self._s is None:
            return GXWrapMode.REPEAT
        return GXWrapMode(self._s.get_int32(0x34))
    
    @property
    def wrap_t(self) -> GXWrapMode:
        if self._s is None:
            return GXWrapMode.REPEAT
        return GXWrapMode(self._s.get_int32(0x38))
    
    @property
    def repeat_s(self) -> int:
        if self._s is None:
            return 1
        return self._s.get_byte(0x3C)
    
    @property
    def repeat_t(self) -> int:
        if self._s is None:
            return 1
        return self._s.get_byte(0x3D)
    
    @property
    def flags(self) -> TOBJ_FLAGS:
        if self._s is None:
            return TOBJ_FLAGS(0)
        return TOBJ_FLAGS(self._s.get_int32(0x40))
    
    @property
    def diffuse_lightmap(self) -> bool:
        return bool(self.flags & TOBJ_FLAGS.LIGHTMAP_DIFFUSE)
    
    @property
    def specular_lightmap(self) -> bool:
        return bool(self.flags & TOBJ_FLAGS.LIGHTMAP_SPECULAR)
    
    @property
    def ambient_lightmap(self) -> bool:
        return bool(self.flags & TOBJ_FLAGS.LIGHTMAP_AMBIENT)
    
    @property
    def blending(self) -> float:
        if self._s is None:
            return 0.0
        return self._s.get_float(0x44)
    
    @property
    def mag_filter(self) -> GXTexFilter:
        if self._s is None:
            return GXTexFilter.GX_LINEAR
        return GXTexFilter(self._s.get_int32(0x48))
    
    @property
    def image_data(self) -> Optional[HSD_Image]:
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x4C)
        if ref_struct is None:
            return None
        return HSD_Image(ref_struct)
    
    @property
    def tlut_data(self) -> Optional[HSD_Tlut]:
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x50)
        if ref_struct is None:
            return None
        return HSD_Tlut(ref_struct)
    
    @property
    def list(self) -> List['HSD_TOBJ']:
        """Get all TOBJs as a list"""
        result = []
        current = self
        while current is not None:
            result.append(current)
            current = current.next
        return result
    
    def get_decoded_image_data(self, mipmap: int = 0) -> Optional[bytes]:
        """
        Direct port of HSD_TOBJ.GetDecodedImageData().
        Returns BGRA pixel data from the texture.
        """
        if self.image_data is not None and self.tlut_data is not None:
            return GXImageConverter.decode_tpl_with_palette(
                self.image_data.format,
                self.image_data.width,
                self.image_data.height,
                self.image_data.image_data,
                self.tlut_data.format,
                self.tlut_data.color_count,
                self.tlut_data.tlut_data,
                mipmap
            )
        
        if self.image_data is not None and self.tlut_data is None:
            return GXImageConverter.decode_tpl(
                self.image_data.format,
                self.image_data.width,
                self.image_data.height,
                self.image_data.image_data,
                mipmap=mipmap
            )
        
        return None
    
    def save_image_png(self, path: str) -> bool:
        """
        Direct port of TOBJExtensions.SaveImagePNG().
        Saves the texture to a PNG file.
        """
        try:
            from PIL import Image
        except ImportError:
            print("Warning: PIL/Pillow not installed. Cannot save textures.")
            return False
        
        if self.image_data is None:
            return False
        
        bgra_bytes = self.get_decoded_image_data()
        if bgra_bytes is None:
            return False
        
        width = self.image_data.width
        height = self.image_data.height
        
        # Create image from BGRA data
        # PIL expects RGBA, so we need to convert BGRA -> RGBA
        rgba_bytes = bytearray(len(bgra_bytes))
        for i in range(0, len(bgra_bytes), 4):
            rgba_bytes[i] = bgra_bytes[i + 2]      # R <- B
            rgba_bytes[i + 1] = bgra_bytes[i + 1]  # G <- G
            rgba_bytes[i + 2] = bgra_bytes[i]      # B <- R
            rgba_bytes[i + 3] = bgra_bytes[i + 3]  # A <- A
        
        image = Image.frombytes('RGBA', (width, height), bytes(rgba_bytes))
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(path) if os.path.dirname(path) else '.', exist_ok=True)
        
        image.save(path, 'PNG')
        return True


# ============================================================================
# HSD_Material.cs - 1:1 Port
# ============================================================================

class HSD_Material:
    """Direct port of HSD_Material class"""
    TrimmedSize = 0x14
    
    def __init__(self, struct_data=None):
        self._s = struct_data
    
    @property
    def amb_r(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_byte(0x00)
    
    @property
    def amb_g(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_byte(0x01)
    
    @property
    def amb_b(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_byte(0x02)
    
    @property
    def amb_a(self) -> int:
        if self._s is None:
            return 255
        return self._s.get_byte(0x03)
    
    @property
    def dif_r(self) -> int:
        if self._s is None:
            return 255
        return self._s.get_byte(0x04)
    
    @property
    def dif_g(self) -> int:
        if self._s is None:
            return 255
        return self._s.get_byte(0x05)
    
    @property
    def dif_b(self) -> int:
        if self._s is None:
            return 255
        return self._s.get_byte(0x06)
    
    @property
    def dif_a(self) -> int:
        if self._s is None:
            return 255
        return self._s.get_byte(0x07)
    
    @property
    def spc_r(self) -> int:
        if self._s is None:
            return 255
        return self._s.get_byte(0x08)
    
    @property
    def spc_g(self) -> int:
        if self._s is None:
            return 255
        return self._s.get_byte(0x09)
    
    @property
    def spc_b(self) -> int:
        if self._s is None:
            return 255
        return self._s.get_byte(0x0A)
    
    @property
    def spc_a(self) -> int:
        if self._s is None:
            return 255
        return self._s.get_byte(0x0B)
    
    @property
    def alpha(self) -> float:
        if self._s is None:
            return 1.0
        return self._s.get_float(0x0C)
    
    @property
    def shininess(self) -> float:
        if self._s is None:
            return 0.0
        return self._s.get_float(0x10)


class HSD_PEDesc:
    """Direct port of HSD_PEDesc class"""
    TrimmedSize = 0x0C
    
    def __init__(self, struct_data=None):
        self._s = struct_data
    
    @property
    def flags(self) -> PIXEL_PROCESS_ENABLE:
        if self._s is None:
            return PIXEL_PROCESS_ENABLE(0)
        return PIXEL_PROCESS_ENABLE(self._s.get_byte(0x00))
    
    @property
    def alpha_ref0(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_byte(0x01)
    
    @property
    def alpha_ref1(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_byte(0x02)
    
    @property
    def destination_alpha(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_byte(0x03)
    
    @property
    def blend_mode(self) -> GXBlendMode:
        if self._s is None:
            return GXBlendMode.GX_NONE
        return GXBlendMode(self._s.get_byte(0x04))
    
    @property
    def src_factor(self) -> GXBlendFactor:
        if self._s is None:
            return GXBlendFactor.GX_BL_ONE
        return GXBlendFactor(self._s.get_byte(0x05))
    
    @property
    def dst_factor(self) -> GXBlendFactor:
        if self._s is None:
            return GXBlendFactor.GX_BL_ZERO
        return GXBlendFactor(self._s.get_byte(0x06))
    
    @property
    def blend_op(self) -> GXLogicOp:
        if self._s is None:
            return GXLogicOp.GX_LO_COPY
        return GXLogicOp(self._s.get_byte(0x07))
    
    @property
    def depth_function(self) -> GXCompareType:
        if self._s is None:
            return GXCompareType.LEqual
        return GXCompareType(self._s.get_byte(0x08))
    
    @property
    def alpha_comp0(self) -> GXCompareType:
        if self._s is None:
            return GXCompareType.Always
        return GXCompareType(self._s.get_byte(0x09))
    
    @property
    def alpha_op(self) -> GXAlphaOp:
        if self._s is None:
            return GXAlphaOp.And
        return GXAlphaOp(self._s.get_byte(0x0A))
    
    @property
    def alpha_comp1(self) -> GXCompareType:
        if self._s is None:
            return GXCompareType.Always
        return GXCompareType(self._s.get_byte(0x0B))


# ============================================================================
# HSD_MOBJ.cs - 1:1 Port (Material Object)
# ============================================================================

class HSD_MOBJ:
    """Direct port of HSD_MOBJ class (Material Object)"""
    TrimmedSize = 0x18
    
    def __init__(self, struct_data=None):
        self._s = struct_data
    
    @property
    def render_flags(self) -> RENDER_MODE:
        if self._s is None:
            return RENDER_MODE(0)
        return RENDER_MODE(self._s.get_int32(0x04))
    
    @property
    def textures(self) -> Optional[HSD_TOBJ]:
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x08)
        if ref_struct is None:
            return None
        return HSD_TOBJ(ref_struct)
    
    @property
    def material(self) -> Optional[HSD_Material]:
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x0C)
        if ref_struct is None:
            return None
        return HSD_Material(ref_struct)
    
    @property
    def pe_desc(self) -> Optional[HSD_PEDesc]:
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x14)
        if ref_struct is None:
            return None
        return HSD_PEDesc(ref_struct)


# ============================================================================
# HSD_POBJ.cs - 1:1 Port (Polygon Object)
# ============================================================================

class HSD_ShapeSet:
    """Direct port of HSD_ShapeSet class"""
    
    def __init__(self, struct_data=None):
        self._s = struct_data
        self._vertex_indices: List[List[int]] = []
        self._normal_indices: List[List[int]] = []

    @property
    def flags(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_uint16(0x00)

    @property
    def shape_count(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_uint16(0x02)

    @property
    def vertex_index_count(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_int32(0x04)

    @property
    def normal_index_count(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_int32(0x10)

    @property
    def vertex_attributes(self) -> Optional[List[GX_Attribute]]:
        if self._s is None:
            return None
        data = self._s.get_reference(0x08)
        if data is None:
            return None
        count = data.length // 0x18
        attributes: List[GX_Attribute] = []
        for i in range(count):
            attr = GX_Attribute()
            attr._s = data.get_embedded_struct(i * 0x18, 0x18)
            attributes.append(attr)
            if attr.AttributeName == GXAttribName.GX_VA_NULL:
                break
        return attributes

    @property
    def normal_attributes(self) -> Optional[List[GX_Attribute]]:
        if self._s is None:
            return None
        data = self._s.get_reference(0x14)
        if data is None:
            return None
        count = data.length // 0x18
        attributes: List[GX_Attribute] = []
        for i in range(count):
            attr = GX_Attribute()
            attr._s = data.get_embedded_struct(i * 0x18, 0x18)
            attributes.append(attr)
            if attr.AttributeName == GXAttribName.GX_VA_NULL:
                break
        return attributes
    
    @property
    def vertex_indices(self) -> List[List[int]]:
        if self._s is None:
            return []
        t = self._s.get_reference(0x0C)
        if t is None:
            return []
        tables: List[List[int]] = []
        index_count = self.vertex_index_count
        for _, ref in sorted(getattr(t, '_references', {}).items()):
            if ref is None:
                return []
            data = []
            for i in range(index_count):
                data.append(ref.get_int16(i * 2))
            tables.append(data)
        return tables
    
    @property
    def normal_indices(self) -> List[List[int]]:
        if self._s is None:
            return []
        t = self._s.get_reference(0x18)
        if t is None:
            return []
        tables: List[List[int]] = []
        index_count = self.normal_index_count
        for _, ref in sorted(getattr(t, '_references', {}).items()):
            if ref is None:
                return []
            if ref.length < index_count * 2:
                continue
            data = []
            for i in range(index_count):
                data.append(ref.get_int16(i * 2))
            tables.append(data)
        return tables


class HSD_POBJ:
    """Direct port of HSD_POBJ class (Polygon Object)"""
    TrimmedSize = 0x18
    
    def __init__(self, struct_data=None):
        self._s = struct_data
        self._jobj_cache: Dict[int, Any] = {}  # For single bound JOBJ lookup
    
    @property
    def next(self) -> Optional['HSD_POBJ']:
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x04)
        if ref_struct is None:
            return None
        return HSD_POBJ(ref_struct)
    
    @property
    def attributes_accessor(self):
        """Get raw attributes accessor"""
        if self._s is None:
            return None
        return self._s.get_reference(0x08)
    
    @property
    def flags(self) -> POBJ_FLAG:
        if self._s is None:
            return POBJ_FLAG(0)
        return POBJ_FLAG(self._s.get_uint16(0x0C))
    
    @property
    def display_list_size(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_int16(0x0E) * 32
    
    @property
    def display_list_buffer(self) -> Optional[bytes]:
        if self._s is None:
            return None
        return self._s.get_buffer(0x10)
    
    @property
    def shape_set(self) -> Optional[HSD_ShapeSet]:
        """Direct port of ShapeSet property"""
        if self._s is None:
            return None
        if (self.flags & POBJ_FLAG.SHAPEANIM) != 0:
            ref_struct = self._s.get_reference(0x14)
            if ref_struct is not None:
                return HSD_ShapeSet(ref_struct)
        return None
    
    @property
    def single_bound_jobj(self) -> Optional[Any]:
        """Direct port of SingleBoundJOBJ property"""
        if self._s is None:
            return None
        if ((self.flags & POBJ_FLAG.ENVELOPE) == 0 and 
            (self.flags & POBJ_FLAG.SHAPEANIM) == 0 and 
            (self.flags & POBJ_FLAG.UNKNOWN2) == 0):
            return self._s.get_reference(0x14)
        return None
    
    @property
    def envelope_weights(self) -> Optional[List[HSD_Envelope]]:
        """Direct port of EnvelopeWeights property"""
        if self._s is None:
            return None
        if (self.flags & POBJ_FLAG.ENVELOPE) == 0:
            return None
        
        # Get the array of envelope pointers
        array_struct = self._s.get_reference(0x14)
        if array_struct is None:
            return None
        
        # Parse as null-terminated pointer array (C# skips nulls, does not stop early)
        envelopes = []
        length = max((array_struct.length // 4) - 1, 0)
        for i in range(length):
            env_struct = array_struct.get_reference(i * 4)
            if env_struct is None:
                continue
            envelopes.append(HSD_Envelope(env_struct))
        
        return envelopes if envelopes else None
    
    def has_attribute(self, name: GXAttribName) -> bool:
        """Direct port of HasAttribute"""
        for attr in self.to_gx_attributes():
            if attr.AttributeName == name:
                return True
        return False
    
    def to_gx_attributes(self) -> List[GX_Attribute]:
        """
        Direct port of ToGXAttributes.
        
        This builds a 'frankenstruct' by concatenating attribute structs and properly
        tracking all references so that Buffer pointers (at offset 0x14) resolve correctly.
        """
        if self._s is None:
            return []
        
        attr_struct = self._s.get_reference(0x08)
        if attr_struct is None:
            return []
        
        # Build frankenstruct data and track references
        # references_map: maps (global_offset_in_concatenated_data) -> (source_struct, local_offset)
        data = bytearray()
        all_references = {}  # global_offset -> reference_struct
        
        def append_struct(src_struct):
            """Append a struct's data and copy its references"""
            nonlocal data, all_references
            if src_struct is None:
                return
            
            current_len = len(data)
            src_data = src_struct.get_data()
            data.extend(src_data)
            
            # Copy references from source struct, adjusting offsets
            if hasattr(src_struct, '_references'):
                for local_offset, ref in src_struct._references.items():
                    global_offset = current_len + local_offset
                    all_references[global_offset] = ref
        
        # Append main attribute struct
        append_struct(attr_struct)
        
        # Append shapeset attributes if present
        shape_set = self.shape_set
        if shape_set is not None and shape_set._s is not None:
            # Append shapeset position attributes
            ss_attr = shape_set._s.get_reference(0x08)
            if ss_attr is not None and ss_attr != attr_struct:
                append_struct(ss_attr)
            
            # Append shapeset normal attributes
            ss_nrm_attr = shape_set._s.get_reference(0x14)
            if ss_nrm_attr is not None:
                append_struct(ss_nrm_attr)
        
        data = bytes(data)
        
        # Parse attributes from frankenstruct
        count = len(data) // 0x18
        attributes = []
        
        for i in range(count):
            offset = i * 0x18
            
            # Extract references that belong to this embedded struct
            # C# GetEmbeddedStruct copies references where key is in [loc, loc+length)
            local_refs = {}
            for global_off, ref in all_references.items():
                if offset <= global_off < offset + 0x18:
                    local_refs[global_off - offset] = ref
            
            # Create embedded struct for this attribute with proper references
            attr = GX_Attribute()
            attr._s = _EmbeddedStruct(data, offset, 0x18, local_refs)
            
            if attr.AttributeName == GXAttribName.GX_VA_NULL:
                attributes.append(attr)
                break
            attributes.append(attr)
        
        return attributes
    
    def to_display_list(self, attrs: List[GX_Attribute] = None) -> GX_DisplayList:
        """Direct port of ToDisplayList"""
        return GX_DisplayList(self, attrs)
    
    @property
    def list(self) -> List['HSD_POBJ']:
        """Get all POBJs as a list"""
        result = []
        current = self
        while current is not None:
            result.append(current)
            current = current.next
        return result


class _EmbeddedStruct:
    """
    Helper class to simulate embedded struct from C#.
    Direct port of HSDStruct.GetEmbeddedStruct behavior.
    
    This properly tracks references copied from source structs so that
    Buffer pointers (e.g., at offset 0x14 in GX_Attribute) can be resolved.
    """
    
    def __init__(self, data: bytes, offset: int, size: int, references: dict = None):
        """
        Args:
            data: The full concatenated data buffer
            offset: Start offset within data for this embedded struct
            size: Size of this embedded struct
            references: Dict mapping local offsets -> reference structs
        """
        self._data = data
        self._offset = offset
        self._size = size
        # References are stored with LOCAL offsets (relative to this struct's start)
        self._references = references if references is not None else {}
    
    def get_int32(self, offset: int) -> int:
        pos = self._offset + offset
        if pos + 4 > len(self._data):
            return 0
        return struct.unpack('>i', self._data[pos:pos+4])[0]
    
    def get_uint16(self, offset: int) -> int:
        pos = self._offset + offset
        if pos + 2 > len(self._data):
            return 0
        return struct.unpack('>H', self._data[pos:pos+2])[0]
    
    def get_int16(self, offset: int) -> int:
        pos = self._offset + offset
        if pos + 2 > len(self._data):
            return 0
        return struct.unpack('>h', self._data[pos:pos+2])[0]
    
    def get_byte(self, offset: int) -> int:
        pos = self._offset + offset
        if pos >= len(self._data):
            return 0
        return self._data[pos]
    
    def get_reference(self, offset: int):
        """Get reference struct at given offset"""
        return self._references.get(offset)
    
    def get_reference_data(self, offset: int) -> Optional[bytes]:
        """Get data from a referenced buffer at given offset"""
        ref = self._references.get(offset)
        if ref is not None:
            return ref.get_data()
        return None


# ============================================================================
# HSD_DOBJ.cs - 1:1 Port (Display Object)
# ============================================================================

class HSD_DOBJ:
    """Direct port of HSD_DOBJ class (Display Object)"""
    TrimmedSize = 0x10
    
    def __init__(self, struct_data=None):
        self._s = struct_data
    
    @property
    def class_name(self) -> Optional[str]:
        if self._s is None:
            return None
        return self._s.get_string(0x00)
    
    @property
    def next(self) -> Optional['HSD_DOBJ']:
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x04)
        if ref_struct is None:
            return None
        return HSD_DOBJ(ref_struct)
    
    @property
    def mobj(self) -> Optional[HSD_MOBJ]:
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x08)
        if ref_struct is None:
            return None
        return HSD_MOBJ(ref_struct)
    
    @property
    def pobj(self) -> Optional[HSD_POBJ]:
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x0C)
        if ref_struct is None:
            return None
        return HSD_POBJ(ref_struct)
    
    @property
    def list(self) -> List['HSD_DOBJ']:
        """Get all DOBJs as a list"""
        result = []
        current = self
        while current is not None:
            result.append(current)
            current = current.next
        return result


# ============================================================================
# Export
# ============================================================================

__all__ = [
    # Flags
    'POBJ_FLAG', 'RENDER_MODE', 'PIXEL_PROCESS_ENABLE', 'TOBJ_FLAGS',
    'COORD_TYPE', 'COLORMAP', 'ALPHAMAP',
    # Classes
    'HSD_Envelope',
    'HSD_Image', 'HSD_Tlut', 'HSD_TOBJ',
    'HSD_Material', 'HSD_PEDesc', 'HSD_MOBJ',
    'HSD_ShapeSet', 'HSD_POBJ',
    'HSD_DOBJ',
]
