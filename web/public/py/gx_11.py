"""
GX (GameCube Graphics) - 1:1 Port from C# HSDRaw/GX

Direct line-by-line port of HSDRaw/GX/*.cs files.
This includes all GX enums, structs, attributes, vertices, and display lists.
"""

import struct
from enum import IntEnum, IntFlag
from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict, Any
import io


# ============================================================================
# GX/Enums.cs - 1:1 Port (356 lines)
# ============================================================================

class GXPrimitiveType(IntEnum):
    """Direct port of GXPrimitiveType enum"""
    Points = 0xB8
    Lines = 0xA8
    LineStrip = 0xB0
    Triangles = 0x90
    TriangleStrip = 0x98
    TriangleFan = 0xA0
    Quads = 0x80


class GXAttribName(IntEnum):
    """Direct port of GXAttribName enum"""
    GX_VA_PNMTXIDX = 0      # position/normal matrix index
    GX_VA_TEX0MTXIDX = 1    # texture 0 matrix index
    GX_VA_TEX1MTXIDX = 2    # texture 1 matrix index
    GX_VA_TEX2MTXIDX = 3    # texture 2 matrix index
    GX_VA_TEX3MTXIDX = 4    # texture 3 matrix index
    GX_VA_TEX4MTXIDX = 5    # texture 4 matrix index
    GX_VA_TEX5MTXIDX = 6    # texture 5 matrix index
    GX_VA_TEX6MTXIDX = 7    # texture 6 matrix index
    GX_VA_TEX7MTXIDX = 8    # texture 7 matrix index
    GX_VA_POS = 9           # position
    GX_VA_NRM = 10          # normal
    GX_VA_CLR0 = 11         # color 0
    GX_VA_CLR1 = 12         # color 1
    GX_VA_TEX0 = 13         # input texture coordinate 0
    GX_VA_TEX1 = 14         # input texture coordinate 1
    GX_VA_TEX2 = 15         # input texture coordinate 2
    GX_VA_TEX3 = 16         # input texture coordinate 3
    GX_VA_TEX4 = 17         # input texture coordinate 4
    GX_VA_TEX5 = 18         # input texture coordinate 5
    GX_VA_TEX6 = 19         # input texture coordinate 6
    GX_VA_TEX7 = 20         # input texture coordinate 7
    GX_POS_MTX_ARRAY = 21   # position matrix array pointer
    GX_NRM_MTX_ARRAY = 22   # normal matrix array pointer
    GX_TEX_MTX_ARRAY = 23   # texture matrix array pointer
    GX_LIGHT_ARRAY = 24     # light parameter array pointer
    GX_VA_NBT = 25          # normal, bi-normal, tangent
    GX_VA_MAX_ATTR = 26     # maximum number of vertex attributes
    GX_VA_NULL = 0xff       # NULL attribute (to mark end of lists)


class GXTexGenSrc(IntEnum):
    """Direct port of GXTexGenSrc enum"""
    GX_TG_POS = 0
    GX_TG_NRM = 1
    GX_TG_BINRM = 2
    GX_TG_TANGENT = 3
    GX_TG_TEX0 = 4
    GX_TG_TEX1 = 5
    GX_TG_TEX2 = 6
    GX_TG_TEX3 = 7
    GX_TG_TEX4 = 8
    GX_TG_TEX5 = 9
    GX_TG_TEX6 = 10
    GX_TG_TEX7 = 11
    GX_TG_TEXCOORD0 = 12
    GX_TG_TEXCOORD1 = 13
    GX_TG_TEXCOORD2 = 14
    GX_TG_TEXCOORD3 = 15
    GX_TG_TEXCOORD4 = 16
    GX_TG_TEXCOORD5 = 17
    GX_TG_TEXCOORD6 = 18
    GX_TG_COLOR0 = 19
    GX_TG_COLOR1 = 20


class GXAttribType(IntEnum):
    """Direct port of GXAttribType enum"""
    GX_NONE = 0
    GX_DIRECT = 1
    GX_INDEX8 = 2
    GX_INDEX16 = 3


class GXCompCnt(IntEnum):
    """Direct port of GXCompCnt enum"""
    PosXY = 0
    PosXYZ = 1
    NrmXYZ = 0
    NrmNBT = 1      # one index per NBT
    NrmNBT3 = 2     # one index per each of N/B/T
    ClrRGB = 0
    ClrRGBA = 1
    TexS = 0
    TexST = 1


class GXCompType(IntEnum):
    """Direct port of GXCompType enum"""
    UInt8 = 0
    Int8 = 1
    UInt16 = 2
    Int16 = 3
    Float = 4
    Unused = 5


class GXCompTypeClr(IntEnum):
    """Direct port of GXCompTypeClr enum"""
    RGB565 = 0
    RGB8 = 1
    RGBX8 = 2
    RGBA4 = 3
    RGBA6 = 4
    RGBA8 = 5


class GXAnisotropy(IntEnum):
    """Direct port of GXAnisotropy enum"""
    GX_ANISO_1 = 0
    GX_ANISO_2 = 1
    GX_ANISO_4 = 2
    GX_MAX_ANISOTROPY = 3


class GXTexFmt(IntEnum):
    """Direct port of GXTexFmt enum"""
    I4 = 0          # Intensity, 4bpp
    I8 = 1          # Intensity, 8bpp
    IA4 = 2         # Intensity, Alpha, 8bpp
    IA8 = 3         # Intensity, Alpha, 16bpp
    RGB565 = 4      # RGB, 16bpp
    RGB5A3 = 5      # RGB, Alpha, 16bpp
    RGBA8 = 6       # RGB, Alpha, 32bpp
    CI4 = 8         # Indexed, 4bpp
    CI8 = 9         # Indexed, 8bpp
    CI14X2 = 10     # Indexed, 14bpp
    CMP = 14        # S3TC Compressed


class GXTexMapID(IntEnum):
    """Direct port of GXTexMapID enum"""
    GX_TEXMAP0 = 0
    GX_TEXMAP1 = 1
    GX_TEXMAP2 = 2
    GX_TEXMAP3 = 3
    GX_TEXMAP4 = 4
    GX_TEXMAP5 = 5
    GX_TEXMAP6 = 6
    GX_TEXMAP7 = 7
    GX_MAX_TEXMAP = 8
    GX_TEXMAP_NULL = 9
    GX_TEXMAP_DISABLE = 10


class GXTlutFmt(IntEnum):
    """Direct port of GXTlutFmt enum"""
    IA8 = 0
    RGB565 = 1
    RGB5A3 = 2


class GXWrapMode(IntEnum):
    """Direct port of GXWrapMode enum"""
    CLAMP = 0
    REPEAT = 1
    MIRROR = 2


class GXTexFilter(IntEnum):
    """Direct port of GXTexFilter enum"""
    GX_NEAR = 0
    GX_LINEAR = 1
    GX_NEAR_MIP_NEAR = 2
    GX_LIN_MIP_NEAR = 3
    GX_NEAR_MIP_LIN = 4
    GX_LIN_MIP_LIN = 5


class GXBlendMode(IntEnum):
    """Direct port of GXBlendMode enum"""
    GX_NONE = 0
    GX_BLEND = 1
    GX_LOGIC = 2
    GX_SUBTRACT = 3


class GXLogicOp(IntEnum):
    """Direct port of GXLogicOp enum"""
    GX_LO_CLEAR = 0
    GX_LO_AND = 1
    GX_LO_REVAND = 2
    GX_LO_COPY = 3
    GX_LO_INVAND = 4
    GX_LO_NOOP = 5
    GX_LO_XOR = 6
    GX_LO_OR = 7
    GX_LO_NOR = 8
    GX_LO_EQUIV = 9
    GX_LO_INV = 10
    GX_LO_REVOR = 11
    GX_LO_INVCOPY = 12
    GX_LO_INVOR = 13
    GX_LO_NAND = 14
    GX_LO_SET = 15


class GXCompareType(IntEnum):
    """Direct port of GXCompareType enum"""
    Never = 0
    Less = 1
    Equal = 2
    LEqual = 3
    Greater = 4
    NEqual = 5
    GEqual = 6
    Always = 7


class GXAlphaOp(IntEnum):
    """Direct port of GXAlphaOp enum"""
    And = 0
    Or = 1
    XOR = 2
    XNOR = 3


class GXBlendFactor(IntEnum):
    """Direct port of GXBlendFactor enum"""
    GX_BL_ZERO = 0
    GX_BL_ONE = 1
    GX_BL_SRCCLR = 2
    GX_BL_INVSRCCLR = 3
    GX_BL_SRCALPHA = 4
    GX_BL_INVSRCALPHA = 5
    GX_BL_DSTALPHA = 6
    GX_BL_INVDSTALPHA = 7


class TevColorOp(IntEnum):
    """Direct port of TevColorOp enum"""
    GX_TEV_ADD = 0
    GX_TEV_SUB = 1
    GX_TEV_COMP_R8_GT = 8
    GX_TEV_COMP_R8_EQ = 9
    GX_TEV_COMP_GR16_GT = 10
    GX_TEV_COMP_GR16_EQ = 11
    GX_TEV_COMP_BGR24_GT = 12
    GX_TEV_COMP_BGR24_EQ = 13
    GX_TEV_COMP_RGB8_GT = 14
    GX_TEV_COMP_RGB8_EQ = 15


class TevAlphaOp(IntEnum):
    """Direct port of TevAlphaOp enum"""
    GX_TEV_ADD = 0
    GX_TEV_SUB = 1
    GX_TEV_COMP_R8_GT = 8
    GX_TEV_COMP_R8_EQ = 9
    GX_TEV_COMP_GR16_GT = 10
    GX_TEV_COMP_GR16_EQ = 11
    GX_TEV_COMP_BGR24_GT = 12
    GX_TEV_COMP_BGR24_EQ = 13
    GX_TEV_COMP_A8_GT = 14
    GX_TEV_COMP_A8_EQ = 15


class TevScale(IntEnum):
    """Direct port of TevScale enum"""
    GX_CS_SCALE_1 = 0
    GX_CS_SCALE_2 = 1
    GX_CS_SCALE_4 = 2
    GX_CS_DIVIDE_2 = 3


class TevBias(IntEnum):
    """Direct port of TevBias enum"""
    GX_TB_ZERO = 0
    GX_TB_ADDHALF = 1
    GX_TB_SUBHALF = 2


class TevColorIn(IntEnum):
    """Direct port of TevColorIn enum"""
    GX_CC_CPREV = 0
    GX_CC_APREV = 1
    GX_CC_C0 = 2
    GC_CC_A0 = 3
    GX_CC_C1 = 4
    GC_CC_A1 = 5
    GX_CC_C2 = 6
    GC_CC_A2 = 7
    GX_CC_TEXC = 8
    GX_CC_TEXA = 9
    GX_CC_RASC = 10
    GX_CC_RASA = 11
    GX_CC_ONE = 12
    GX_CC_HALF = 13
    GX_CC_KONST = 14
    GX_CC_ZERO = 15


class GXBrightnessDistance(IntEnum):
    """Direct port of GXBrightnessDistance enum"""
    GX_DA_OFF = 0
    GX_DA_GENTLE = 1
    GX_DA_MEDIUM = 2
    GX_DA_STEEP = 3


class GXSpotFunc(IntEnum):
    """Direct port of GXSpotFunc enum"""
    GX_SP_OFF = 0
    GX_SP_COS = 2
    GX_SP_FLAT = 1
    GX_SP_COS2 = 3
    GX_SP_SHARP = 4
    GX_SP_RING1 = 5
    GX_SP_RING2 = 6


# ============================================================================
# GX/Structs.cs - 1:1 Port (151 lines)
# ============================================================================

@dataclass
class GXVector4:
    """Direct port of GXVector4 struct"""
    X: float = 0.0
    Y: float = 0.0
    Z: float = 0.0
    W: float = 0.0
    
    def __str__(self):
        return f"({self.X}, {self.Y}, {self.Z}, {self.W})"


@dataclass
class GXColor4:
    """Direct port of GXColor4 struct"""
    R: float = 0.0
    G: float = 0.0
    B: float = 0.0
    A: float = 0.0
    
    def to_bytes(self) -> bytes:
        """Direct port of ToBytes"""
        return bytes([
            int(0xFF if self.R > 1 else self.R * 0xFF),
            int(0xFF if self.G > 1 else self.G * 0xFF),
            int(0xFF if self.B > 1 else self.B * 0xFF),
            int(0xFF if self.A > 1 else self.A * 0xFF),
        ])
    
    def __str__(self):
        return f"({self.R}, {self.G}, {self.B}, {self.A})"


@dataclass
class GXVector3:
    """Direct port of GXVector3 struct"""
    X: float = 0.0
    Y: float = 0.0
    Z: float = 0.0
    
    def __eq__(self, other):
        if not isinstance(other, GXVector3):
            return False
        return self.X == other.X and self.Y == other.Y and self.Z == other.Z
    
    def __hash__(self):
        hash_code = -307843816
        hash_code = hash_code * -1521134295 + hash(self.X)
        hash_code = hash_code * -1521134295 + hash(self.Y)
        hash_code = hash_code * -1521134295 + hash(self.Z)
        return hash_code
    
    def __add__(self, other: 'GXVector3') -> 'GXVector3':
        return GXVector3(self.X + other.X, self.Y + other.Y, self.Z + other.Z)
    
    def __truediv__(self, v: float) -> 'GXVector3':
        return GXVector3(self.X / v, self.Y / v, self.Z / v)
    
    @staticmethod
    def distance(point1: 'GXVector3', point2: 'GXVector3') -> float:
        import math
        delta_x = point2.X - point1.X
        delta_y = point2.Y - point1.Y
        delta_z = point2.Z - point1.Z
        return math.sqrt(delta_x * delta_x + delta_y * delta_y + delta_z * delta_z)
    
    def __str__(self):
        return f"({self.X}, {self.Y}, {self.Z})"


@dataclass
class GXVector2:
    """Direct port of GXVector2 struct"""
    X: float = 0.0
    Y: float = 0.0
    
    def __eq__(self, other):
        if not isinstance(other, GXVector2):
            return False
        return self.X == other.X and self.Y == other.Y
    
    def __hash__(self):
        hash_code = 1861411795
        hash_code = hash_code * -1521134295 + hash(self.X)
        hash_code = hash_code * -1521134295 + hash(self.Y)
        return hash_code


# ============================================================================
# GX/GX_Vertex.cs - 1:1 Port (79 lines)
# ============================================================================

@dataclass
class GX_Vertex:
    """Direct port of GX_Vertex struct"""
    PNMTXIDX: int = 0
    TEX0MTXIDX: int = 0
    TEX1MTXIDX: int = 0
    TEX2MTXIDX: int = 0
    POS: GXVector3 = field(default_factory=GXVector3)
    NRM: GXVector3 = field(default_factory=GXVector3)
    TAN: GXVector3 = field(default_factory=GXVector3)
    BITAN: GXVector3 = field(default_factory=GXVector3)
    CLR0: GXColor4 = field(default_factory=GXColor4)
    CLR1: GXColor4 = field(default_factory=GXColor4)
    TEX0: GXVector2 = field(default_factory=GXVector2)
    TEX1: GXVector2 = field(default_factory=GXVector2)
    TEX2: GXVector2 = field(default_factory=GXVector2)
    TEX3: GXVector2 = field(default_factory=GXVector2)
    TEX4: GXVector2 = field(default_factory=GXVector2)
    TEX5: GXVector2 = field(default_factory=GXVector2)
    TEX6: GXVector2 = field(default_factory=GXVector2)
    TEX7: GXVector2 = field(default_factory=GXVector2)
    
    Stride = (1 + 1 + 3 + 3 + 3 + 3 + 4 + 4 + 2 + 2 + 2 + 2 + 2 + 2 + 2 + 2) * 4


@dataclass
class GX_Shape:
    """Direct port of GX_Shape struct"""
    POS: GXVector3 = field(default_factory=GXVector3)
    NRM: GXVector3 = field(default_factory=GXVector3)
    
    Stride = (3 + 3) * 4


# ============================================================================
# GX/GX_PrimitiveGroup.cs - 1:1 Port (206 lines)
# ============================================================================

@dataclass
class GX_IndexGroup:
    """Direct port of GX_IndexGroup class"""
    Indices: List[int] = field(default_factory=list)
    Clr0: Optional[bytes] = None
    Clr1: Optional[bytes] = None


class GX_PrimitiveGroup:
    """Direct port of GX_PrimitiveGroup class"""
    
    def __init__(self):
        self.PrimitiveType: GXPrimitiveType = GXPrimitiveType.Triangles
        self.Indices: List[GX_IndexGroup] = []
    
    @property
    def Count(self) -> int:
        return len(self.Indices)
    
    def read(self, reader: io.BytesIO, attributes: List['GX_Attribute']) -> bool:
        """Direct port of Read method"""
        prim_type_byte = reader.read(1)
        if len(prim_type_byte) == 0:
            return False
        
        prim_type = prim_type_byte[0]
        if prim_type == 0:
            return False
        
        self.PrimitiveType = GXPrimitiveType(prim_type)
        
        count_bytes = reader.read(2)
        count = struct.unpack('>H', count_bytes)[0]
        
        self.Indices = []
        for j in range(count):
            g = GX_IndexGroup()
            g.Indices = [0] * len(attributes)
            i = 0
            
            for att in attributes:
                if att.AttributeName == GXAttribName.GX_VA_NULL:
                    continue
                
                if att.AttributeType == GXAttribType.GX_DIRECT:
                    if att.AttributeName == GXAttribName.GX_VA_CLR0:
                        g.Clr0 = self._read_direct_gx_color(reader, int(att.CompType))
                    elif att.AttributeName == GXAttribName.GX_VA_CLR1:
                        g.Clr1 = self._read_direct_gx_color(reader, int(att.CompType))
                    else:
                        b = reader.read(1)
                        g.Indices[i] = b[0] if b else 0
                elif att.AttributeType == GXAttribType.GX_INDEX8:
                    b = reader.read(1)
                    g.Indices[i] = b[0] if b else 0
                elif att.AttributeType == GXAttribType.GX_INDEX16:
                    b = reader.read(2)
                    g.Indices[i] = struct.unpack('>H', b)[0] if len(b) == 2 else 0
                
                i += 1
            
            self.Indices.append(g)
        
        return True
    
    @staticmethod
    def _read_direct_gx_color(reader: io.BytesIO, comp_type: int) -> bytes:
        """Direct port of ReadDirectGXColor"""
        clr = bytearray([255, 255, 255, 255])
        
        if comp_type == 0:  # GX_RGB565
            b = struct.unpack('>H', reader.read(2))[0]
            clr[0] = ((((b >> 11) & 0x1F) << 3) | (((b >> 11) & 0x1F) >> 2)) & 0xFF
            clr[1] = ((((b >> 5) & 0x3F) << 2) | (((b >> 5) & 0x3F) >> 4)) & 0xFF
            clr[2] = ((((b) & 0x1F) << 3) | (((b) & 0x1F) >> 2)) & 0xFF
            clr[3] = 255
        elif comp_type == 1:  # GX_RGB888
            clr[0] = reader.read(1)[0]
            clr[1] = reader.read(1)[0]
            clr[2] = reader.read(1)[0]
            clr[3] = 255
        elif comp_type == 2:  # GX_RGBX888
            clr[0] = reader.read(1)[0]
            clr[1] = reader.read(1)[0]
            clr[2] = reader.read(1)[0]
            clr[3] = reader.read(1)[0]
        elif comp_type == 3:  # GX_RGBA4
            b = struct.unpack('>H', reader.read(2))[0]
            clr[0] = ((((b >> 12) & 0xF) << 4) | ((b >> 12) & 0xF)) & 0xFF
            clr[1] = ((((b >> 8) & 0xF) << 4) | ((b >> 8) & 0xF)) & 0xFF
            clr[2] = ((((b >> 4) & 0xF) << 4) | ((b >> 4) & 0xF)) & 0xFF
            clr[3] = ((((b) & 0xF) << 4) | ((b) & 0xF)) & 0xFF
        elif comp_type == 4:  # GX_RGBA6
            b = (reader.read(1)[0] << 16) | (reader.read(1)[0] << 8) | (reader.read(1)[0])
            clr[0] = ((((b >> 18) & 0x3F) << 2) | (((b >> 18) & 0x3F) >> 4)) & 0xFF
            clr[1] = ((((b >> 12) & 0x3F) << 2) | (((b >> 12) & 0x3F) >> 4)) & 0xFF
            clr[2] = ((((b >> 6) & 0x3F) << 2) | (((b >> 6) & 0x3F) >> 4)) & 0xFF
            clr[3] = ((((b) & 0x3F) << 2) | (((b) & 0x3F) >> 4)) & 0xFF
        elif comp_type == 5:  # GX_RGBX888
            clr[0] = reader.read(1)[0]
            clr[1] = reader.read(1)[0]
            clr[2] = reader.read(1)[0]
            clr[3] = reader.read(1)[0]
        
        return bytes(clr)


# ============================================================================
# GX/GX_Attribute.cs - 1:1 Port (197 lines)
# ============================================================================

class GX_Attribute:
    """Direct port of GX_Attribute class"""
    
    TrimmedSize = 0x18
    
    def __init__(self, struct_data: 'HSDStruct' = None):
        self._s = struct_data
        self._buffer_data: Optional[bytes] = None
    
    @property
    def AttributeName(self) -> GXAttribName:
        if self._s is None:
            return GXAttribName.GX_VA_NULL
        return GXAttribName(self._s.get_int32(0))
    
    @property
    def AttributeType(self) -> GXAttribType:
        if self._s is None:
            return GXAttribType.GX_NONE
        return GXAttribType(self._s.get_int32(4))
    
    @property
    def CompCount(self) -> GXCompCnt:
        if self._s is None:
            return GXCompCnt.PosXYZ
        return GXCompCnt(self._s.get_int32(0x08))
    
    @property
    def CompType(self) -> GXCompType:
        if self._s is None:
            return GXCompType.Float
        return GXCompType(self._s.get_int32(0x0C))
    
    @property
    def Scale(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_byte(0x10)
    
    @property
    def Stride(self) -> int:
        if self._s is None:
            return 0
        return self._s.get_int16(0x12)
    
    @property
    def Count(self) -> int:
        if self.Buffer is not None and self.Stride != 0:
            return len(self.Buffer) // self.Stride
        return 0
    
    @property
    def Buffer(self) -> Optional[bytes]:
        if self._s is None:
            return None
        return self._s.get_reference_data(0x14)
    
    def get_decoded_data_at(self, index: int) -> List[float]:
        """Direct port of GetDecodedDataAt"""
        if self.AttributeName in (GXAttribName.GX_VA_CLR0, GXAttribName.GX_VA_CLR1):
            return self._get_color_at(index)
        
        size = self.Stride
        comp_type = self.CompType
        
        if comp_type == GXCompType.UInt16:
            size //= 2
        elif comp_type == GXCompType.Int16:
            size //= 2
        elif comp_type == GXCompType.Float:
            size //= 4
        
        a = [0.0] * size
        buffer = self.Buffer
        
        if buffer is None:
            return a
        
        offset = self.Stride * index
        
        if comp_type == GXCompType.UInt8:
            for i in range(size):
                if offset + i < len(buffer):
                    a[i] = buffer[offset + i]
        elif comp_type == GXCompType.Int8:
            for i in range(size):
                if offset + i < len(buffer):
                    val = buffer[offset + i]
                    a[i] = val if val < 128 else val - 256
        elif comp_type == GXCompType.UInt16:
            for i in range(size):
                if offset + (i * 2) + 1 < len(buffer):
                    a[i] = struct.unpack('>H', buffer[offset + (i * 2):offset + (i * 2) + 2])[0]
        elif comp_type == GXCompType.Int16:
            for i in range(size):
                if offset + (i * 2) + 1 < len(buffer):
                    a[i] = struct.unpack('>h', buffer[offset + (i * 2):offset + (i * 2) + 2])[0]
        elif comp_type == GXCompType.Float:
            for i in range(size):
                if offset + (i * 4) + 3 < len(buffer):
                    a[i] = struct.unpack('>f', buffer[offset + (i * 4):offset + (i * 4) + 4])[0]
        else:
            for i in range(size):
                if offset + i < len(buffer):
                    a[i] = buffer[offset + i]
        
        # Apply scale
        scale_factor = 1 << self.Scale
        for i in range(len(a)):
            a[i] = a[i] / scale_factor
        
        return a
    
    def _get_color_at(self, index: int) -> List[float]:
        """Direct port of GetColorAt"""
        c = [1.0, 1.0, 1.0, 1.0]
        
        offset = index * self.Stride
        buffer = self.Buffer
        
        if buffer is None:
            return c
        
        comp_type = int(self.CompType)
        
        if comp_type == int(GXCompTypeClr.RGB565):
            pixel = struct.unpack('>H', buffer[offset:offset + 2])[0]
            c[0] = ((((pixel >> 0) & 0x1F) << 3) & 0xff) / 255.0
            c[1] = ((((pixel >> 5) & 0x3F) << 2) & 0xff) / 255.0
            c[2] = ((((pixel >> 11) & 0x1F) << 3) & 0xff) / 255.0
            c[3] = 1.0
        elif comp_type == int(GXCompTypeClr.RGB8):
            c[0] = buffer[offset] / 255.0
            c[1] = buffer[offset + 1] / 255.0
            c[2] = buffer[offset + 2] / 255.0
            c[3] = 1.0
        elif comp_type == int(GXCompTypeClr.RGBA4):
            c[0] = (buffer[offset] >> 4) * 16 / 255.0
            c[1] = (buffer[offset] & 0xF) * 16 / 255.0
            c[2] = (buffer[offset + 1] >> 4) * 16 / 255.0
            c[3] = (buffer[offset + 1] & 0xF) * 16 / 255.0
        elif comp_type == int(GXCompTypeClr.RGBA6):
            p = (buffer[offset] << 16) | (buffer[offset + 1] << 8) | buffer[offset + 2]
            p &= 0xFFFFFF
            c[0] = ((p >> 18) & 0x3F) / 0x3F
            c[1] = ((p >> 12) & 0x3F) / 0x3F
            c[2] = ((p >> 6) & 0x3F) / 0x3F
            c[3] = ((p) & 0x3F) / 0x3F
        elif comp_type == int(GXCompTypeClr.RGBA8):
            c[0] = buffer[offset] / 255.0
            c[1] = buffer[offset + 1] / 255.0
            c[2] = buffer[offset + 2] / 255.0
            c[3] = buffer[offset + 3] / 255.0
        elif comp_type == int(GXCompTypeClr.RGBX8):
            c[0] = buffer[offset] / 255.0
            c[1] = buffer[offset + 1] / 255.0
            c[2] = buffer[offset + 2] / 255.0
            c[3] = buffer[offset + 3] / 255.0
        
        return c
    
    def __str__(self):
        return f"({self.AttributeName.name}, {self.Count}, {self.AttributeType.name}, {self.CompCount.name}, {self.CompType.name})"


# ============================================================================
# GX/GX_DisplayList.cs - 1:1 Port (101 lines)
# ============================================================================

class GX_DisplayList:
    """Direct port of GX_DisplayList class"""
    
    def __init__(self, pobj: 'HSD_POBJ' = None, attrs: List[GX_Attribute] = None):
        self.Primitives: List[GX_PrimitiveGroup] = []
        self.Attributes: List[GX_Attribute] = []
        self.Envelopes: List = []
        self.Vertices: List[GX_Vertex] = []
        self.ShapeSets: List[List[GX_Shape]] = []
        
        if pobj is not None:
            # Read attributes
            if attrs is None:
                attrs = pobj.to_gx_attributes()
            
            # Validate that attributes end with GX_VA_NULL
            if attrs and attrs[-1].AttributeName != GXAttribName.GX_VA_NULL:
                import sys
                print("Warning: Attribute buffer does not end with null vertex attribute", file=sys.stderr)
            
            self.Attributes = attrs
            
            # Read display list buffer
            self._open(pobj.display_list_buffer)
            
            # Load vertices
            try:
                from .gx_vertex_accessor import GX_VertexAccessor
            except ImportError:
                from gx_vertex_accessor import GX_VertexAccessor
            self.Vertices = GX_VertexAccessor.get_decoded_vertices(self, pobj)
            
            # Load shape sets if they exist (direct port of C# logic)
            if pobj.shape_set is not None:
                vertex_indices = pobj.shape_set.vertex_indices
                if vertex_indices is not None:
                    for i in range(len(vertex_indices)):
                        self.ShapeSets.append(GX_VertexAccessor.get_shape_set(self, pobj, i))
            
            # Get envelopes
            if pobj.envelope_weights is not None:
                self.Envelopes = pobj.envelope_weights
    
    def _open(self, buffer: bytes):
        """Direct port of Open method"""
        if buffer is None:
            return
        
        if len(self.Attributes) == 0 or self.Attributes[-1].AttributeName != GXAttribName.GX_VA_NULL:
            return
        
        reader = io.BytesIO(buffer)
        while reader.tell() < len(buffer):
            g = GX_PrimitiveGroup()
            if not g.read(reader, self.Attributes):
                break
            self.Primitives.append(g)


# ============================================================================
# Export for use
# ============================================================================

__all__ = [
    # Enums
    'GXPrimitiveType', 'GXAttribName', 'GXTexGenSrc', 'GXAttribType',
    'GXCompCnt', 'GXCompType', 'GXCompTypeClr', 'GXAnisotropy',
    'GXTexFmt', 'GXTexMapID', 'GXTlutFmt', 'GXWrapMode', 'GXTexFilter',
    'GXBlendMode', 'GXLogicOp', 'GXCompareType', 'GXAlphaOp', 'GXBlendFactor',
    'TevColorOp', 'TevAlphaOp', 'TevScale', 'TevBias', 'TevColorIn',
    'GXBrightnessDistance', 'GXSpotFunc',
    # Structs
    'GXVector4', 'GXColor4', 'GXVector3', 'GXVector2',
    # Vertex
    'GX_Vertex', 'GX_Shape',
    # Primitive
    'GX_IndexGroup', 'GX_PrimitiveGroup',
    # Attribute
    'GX_Attribute',
    # Display List
    'GX_DisplayList',
]
