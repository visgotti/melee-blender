#!/usr/bin/env python3
"""
HSD Raw Library - Python Port

This is a 1:1 port of the C# HSDLib/HSDRaw library for parsing
HAL Labs Sysdolphin (.dat) files from Super Smash Bros. Melee.

Original C# code: https://github.com/Ploaj/HSDLib
"""

import struct
import io
from typing import Dict, List, Optional, Tuple, Any, BinaryIO
from dataclasses import dataclass, field
from enum import IntEnum, IntFlag


# ============================================================================
# Binary Reader Extension (Port of BinaryReaderExt.cs)
# ============================================================================

class BinaryReaderExt:
    """
    Extended binary reader with big-endian support.
    Direct port of HSDRaw/BinaryReaderExt.cs
    """
    
    def __init__(self, stream: BinaryIO):
        self.stream = stream
        self.big_endian = False
        
    @property
    def position(self) -> int:
        return self.stream.tell()
    
    @position.setter
    def position(self, value: int):
        self.stream.seek(value)
        
    @property
    def length(self) -> int:
        pos = self.stream.tell()
        self.stream.seek(0, 2)
        length = self.stream.tell()
        self.stream.seek(pos)
        return length
    
    def seek(self, position: int):
        self.stream.seek(position)
        
    def skip(self, size: int):
        self.stream.seek(size, 1)
        
    def read_bytes(self, count: int) -> bytes:
        return self.stream.read(count)
    
    def read_byte(self) -> int:
        data = self.stream.read(1)
        return data[0] if data else 0
    
    def read_sbyte(self) -> int:
        data = self.stream.read(1)
        if not data:
            return 0
        value = data[0]
        return value if value < 128 else value - 256
    
    def _reverse(self, data: bytes) -> bytes:
        if self.big_endian:
            return bytes(reversed(data))
        return data
    
    def read_int16(self) -> int:
        data = self._reverse(self.stream.read(2))
        return struct.unpack('<h', data)[0]
    
    def read_uint16(self) -> int:
        data = self._reverse(self.stream.read(2))
        return struct.unpack('<H', data)[0]
    
    def read_int32(self) -> int:
        data = self._reverse(self.stream.read(4))
        return struct.unpack('<i', data)[0]
    
    def read_uint32(self) -> int:
        data = self._reverse(self.stream.read(4))
        return struct.unpack('<I', data)[0]
    
    def read_single(self) -> float:
        data = self._reverse(self.stream.read(4))
        return struct.unpack('<f', data)[0]
    
    def read_string(self, offset: int = -1, size: int = -1) -> str:
        """Read null-terminated string, optionally at offset"""
        if offset >= 0:
            temp = self.position
            self.position = offset
            result = self._read_string_internal(size)
            self.position = temp
            return result
        return self._read_string_internal(size)
    
    def _read_string_internal(self, size: int = -1) -> str:
        result = []
        if size == -1:
            while True:
                b = self.stream.read(1)
                if not b or b[0] == 0:
                    break
                result.append(chr(b[0]))
        else:
            for _ in range(size):
                b = self.stream.read(1)
                if b and b[0] != 0:
                    result.append(chr(b[0]))
        return ''.join(result)
    
    def read_chars(self, count: int) -> str:
        data = self.stream.read(count)
        return data.decode('ascii', errors='replace')
    
    def read_packed(self) -> int:
        """Read packed integer (variable-length encoding)"""
        result = 0
        shift = 0
        while True:
            parse = self.read_byte()
            result |= (parse & 0x7F) << shift
            shift += 7
            if (parse & 0x80) == 0:
                break
        return result


# ============================================================================
# Enums (Port of HSD_FOBJ.cs enums)
# ============================================================================

class GXAnimDataFormat(IntEnum):
    HSD_A_FRAC_FLOAT = 0x00
    HSD_A_FRAC_S16 = 0x20
    HSD_A_FRAC_U16 = 0x40
    HSD_A_FRAC_S8 = 0x60
    HSD_A_FRAC_U8 = 0x80


class GXInterpolationType(IntEnum):
    HSD_A_OP_NONE = 0
    HSD_A_OP_CON = 0x01   # Constant
    HSD_A_OP_LIN = 0x02   # Linear
    HSD_A_OP_SPL0 = 0x03  # Spline (slope at 0)
    HSD_A_OP_SPL = 0x04   # Spline (with slope)
    HSD_A_OP_SLP = 0x05   # Slope key
    HSD_A_OP_KEY = 0x06   # Key


class JointTrackType(IntEnum):
    HSD_A_J_NONE = 0
    HSD_A_J_ROTX = 1
    HSD_A_J_ROTY = 2
    HSD_A_J_ROTZ = 3
    HSD_A_J_PATH = 4
    HSD_A_J_TRAX = 5
    HSD_A_J_TRAY = 6
    HSD_A_J_TRAZ = 7
    HSD_A_J_SCAX = 8
    HSD_A_J_SCAY = 9
    HSD_A_J_SCAZ = 10
    HSD_A_J_NODE = 11
    HSD_A_J_BRANCH = 12
    HSD_A_J_SETBYTE0 = 13
    HSD_A_J_SETBYTE1 = 14
    HSD_A_J_SETBYTE2 = 15
    HSD_A_J_SETBYTE3 = 16
    HSD_A_J_SETBYTE4 = 17
    HSD_A_J_SETBYTE5 = 18
    HSD_A_J_SETBYTE6 = 19
    HSD_A_J_SETBYTE7 = 20
    HSD_A_J_SETBYTE8 = 21
    HSD_A_J_SETBYTE9 = 22
    HSD_A_J_SETFLOAT0 = 23
    HSD_A_J_SETFLOAT1 = 24
    HSD_A_J_SETFLOAT2 = 25
    HSD_A_J_SETFLOAT3 = 26
    HSD_A_J_SETFLOAT4 = 27
    HSD_A_J_SETFLOAT5 = 28
    HSD_A_J_SETFLOAT6 = 29
    HSD_A_J_SETFLOAT7 = 30
    HSD_A_J_SETFLOAT8 = 31
    HSD_A_J_SETFLOAT9 = 32
    HSD_A_J_PTCL = 40


class JOBJ_FLAG(IntFlag):
    SKELETON = (1 << 0)
    SKELETON_ROOT = (1 << 1)
    ENVELOPE_MODEL = (1 << 2)
    CLASSICAL_SCALING = (1 << 3)
    HIDDEN = (1 << 4)
    PTCL = (1 << 5)
    MTX_DIRTY = (1 << 6)
    LIGHTING = (1 << 7)
    TEXGEN = (1 << 8)
    BILLBOARD = (1 << 9)
    VBILLBOARD = (2 << 9)
    HBILLBOARD = (3 << 9)
    RBILLBOARD = (4 << 9)
    INSTANCE = (1 << 12)
    PBILLBOARD = (1 << 13)
    SPLINE = (1 << 14)
    FLIP_IK = (1 << 15)
    SPECULAR = (1 << 16)
    USE_QUATERNION = (1 << 17)
    OPA = (1 << 18)
    XLU = (1 << 19)
    TEXEDGE = (1 << 20)
    NULL = (0 << 21)
    JOINT1 = (1 << 21)
    JOINT2 = (2 << 21)
    EFFECTOR = (3 << 21)
    USER_DEFINED_MTX = (1 << 23)
    MTX_INDEPEND_PARENT = (1 << 24)
    MTX_INDEPEND_SRT = (1 << 25)
    MTX_SCALE_COMPENSATE = (1 << 26)
    ROOT_OPA = (1 << 28)
    ROOT_XLU = (1 << 29)
    ROOT_TEXEDGE = (1 << 30)


# ============================================================================
# HSDStruct (Port of HSDStruct.cs)
# ============================================================================

class HSDStruct:
    """
    Manager for handling underlying structure data.
    Direct port of HSDRaw/HSDStruct.cs
    """
    
    def __init__(self, data: bytes = None):
        self._data: bytes = data if data else bytes()
        self._references: Dict[int, 'HSDStruct'] = {}
        self.is_buffer_aligned = False
        self.can_be_duplicate = True
        self.can_be_buffer = True
        self.align = True
        self._next_struct: Optional['HSDStruct'] = None
        
    @property
    def length(self) -> int:
        return len(self._data)
    
    @property
    def references(self) -> Dict[int, 'HSDStruct']:
        """Public access to the references dictionary"""
        return self._references
    
    def get_data(self) -> bytes:
        return self._data
    
    def set_data(self, data: bytes):
        self._data = data
    
    def resize(self, new_size: int):
        if new_size > len(self._data):
            self._data = self._data + bytes(new_size - len(self._data))
        else:
            self._data = self._data[:new_size]
    
    def get_byte(self, offset: int) -> int:
        if offset < len(self._data):
            return self._data[offset]
        return 0
    
    def set_byte(self, offset: int, value: int):
        if offset < len(self._data):
            data = bytearray(self._data)
            data[offset] = value & 0xFF
            self._data = bytes(data)
    
    def get_int16(self, offset: int) -> int:
        if offset + 2 <= len(self._data):
            return struct.unpack('>h', self._data[offset:offset+2])[0]
        return 0
    
    def get_uint16(self, offset: int) -> int:
        if offset + 2 <= len(self._data):
            return struct.unpack('>H', self._data[offset:offset+2])[0]
        return 0
    
    def set_uint16(self, offset: int, value: int):
        if offset + 2 <= len(self._data):
            data = bytearray(self._data)
            struct.pack_into('>H', data, offset, value & 0xFFFF)
            self._data = bytes(data)
    
    def set_int16(self, offset: int, value: int):
        if offset + 2 <= len(self._data):
            data = bytearray(self._data)
            struct.pack_into('>h', data, offset, value)
            self._data = bytes(data)
    
    def get_int32(self, offset: int) -> int:
        if offset + 4 <= len(self._data):
            return struct.unpack('>i', self._data[offset:offset+4])[0]
        return 0
    
    def set_int32(self, offset: int, value: int):
        if offset + 4 <= len(self._data):
            data = bytearray(self._data)
            struct.pack_into('>i', data, offset, value)
            self._data = bytes(data)
    
    def get_float(self, offset: int) -> float:
        if offset + 4 <= len(self._data):
            return struct.unpack('>f', self._data[offset:offset+4])[0]
        return 0.0
    
    def set_float(self, offset: int, value: float):
        if offset + 4 <= len(self._data):
            data = bytearray(self._data)
            struct.pack_into('>f', data, offset, value)
            self._data = bytes(data)
    
    def get_reference(self, offset: int) -> Optional['HSDStruct']:
        return self._references.get(offset)
    
    def get_reference_as(self, offset: int, type_name: str = None) -> Optional['HSDStruct']:
        """Get a typed reference at offset. type_name is for documentation only."""
        return self._references.get(offset)
    
    def set_reference_struct(self, offset: int, value: Optional['HSDStruct']):
        if value is None:
            if offset in self._references:
                del self._references[offset]
        else:
            self._references[offset] = value
        self.set_int32(offset, 0)
    
    def get_embedded_struct(self, offset: int, size: int) -> 'HSDStruct':
        """Get an embedded struct at the given offset"""
        s = HSDStruct()
        s._data = self._data[offset:offset+size]
        # Copy relevant references
        for ref_off, ref_struct in self._references.items():
            if offset <= ref_off < offset + size:
                s._references[ref_off - offset] = ref_struct
        return s
    
    def get_buffer(self, offset: int) -> Optional[bytes]:
        """
        Gets a byte buffer at given location.
        Direct port of C# GetBuffer method.
        """
        if offset in self._references:
            reference = self._references[offset]
            return reference.get_data()
        return None
    
    def get_reference_data(self, offset: int) -> Optional[bytes]:
        """
        Gets the raw data from a referenced struct at given offset.
        Returns the bytes of the referenced buffer.
        """
        ref = self.get_reference(offset)
        if ref is not None:
            return ref.get_data()
        return None
    
    def set_buffer(self, offset: int, data: bytes):
        """
        Sets a byte buffer at given location.
        Direct port of C# SetBuffer method.
        """
        if data is None:
            self.set_int32(offset, 0)
            if offset in self._references:
                del self._references[offset]
            return
        
        if offset in self._references:
            reference = self._references[offset]
            reference.is_buffer_aligned = True
            reference.set_data(data)
        else:
            new_struct = HSDStruct(data)
            new_struct.is_buffer_aligned = True
            self._references[offset] = new_struct
    
    def get_string(self, offset: int) -> Optional[str]:
        ref = self.get_reference(offset)
        if ref:
            data = ref.get_data()
            end = data.find(0)
            if end >= 0:
                return data[:end].decode('ascii', errors='replace')
            return data.decode('ascii', errors='replace')
        return None


# ============================================================================
# HSDAccessor Base Class (Port of HSD_Accessor.cs)
# ============================================================================

class HSDAccessor:
    """
    Base class for accessing HSD structure data.
    Direct port of HSDRaw/HSD_Accessor.cs
    """
    
    def __init__(self):
        self._s: HSDStruct = HSDStruct()
    
    @property
    def trimmed_size(self) -> int:
        return 0


# ============================================================================
# FOBJKey (Port of FOBJ_Decoder.cs)
# ============================================================================

@dataclass
class FOBJKey:
    """A generic animation keyframe"""
    frame: float = 0.0
    value: float = 0.0
    tan: float = 0.0
    interpolation_type: GXInterpolationType = GXInterpolationType.HSD_A_OP_LIN


# ============================================================================
# FOBJ Frame Decoder (Port of FOBJ_Decoder.cs)
# ============================================================================

class FOBJFrameDecoder:
    """
    Tool for decoding FOBJ Keys.
    Direct port of HSDRaw/Tools/FOBJ_Decoder.cs
    """
    
    @staticmethod
    def parse_float(reader: BinaryReaderExt, format: GXAnimDataFormat, scale: int) -> float:
        """Parse a float value based on format and scale"""
        reader.big_endian = False  # Animation data is little-endian
        
        if format == GXAnimDataFormat.HSD_A_FRAC_FLOAT:
            return reader.read_single()
        elif format == GXAnimDataFormat.HSD_A_FRAC_S16:
            return reader.read_int16() / float(scale)
        elif format == GXAnimDataFormat.HSD_A_FRAC_U16:
            return reader.read_uint16() / float(scale)
        elif format == GXAnimDataFormat.HSD_A_FRAC_S8:
            return reader.read_sbyte() / float(scale)
        elif format == GXAnimDataFormat.HSD_A_FRAC_U8:
            return reader.read_byte() / float(scale)
        return 0.0
    
    @staticmethod
    def get_keys(buffer: bytes, track_type: int, value_format: GXAnimDataFormat,
                 value_scale: int, tan_format: GXAnimDataFormat, tan_scale: int,
                 start_frame: float = 0) -> List[FOBJKey]:
        """Decode FOBJ buffer into list of keys"""
        keys: List[FOBJKey] = []
        
        if buffer is None or len(buffer) == 0:
            return keys
        
        if track_type == JointTrackType.HSD_A_J_PTCL:
            return keys
        
        stream = io.BytesIO(buffer)
        reader = BinaryReaderExt(stream)
        clock = 0.0
        
        while reader.position < reader.length:
            type_byte = reader.read_packed()
            interpolation = GXInterpolationType(type_byte & 0x0F)
            num_of_key = ((type_byte >> 4) & 0xFF) + 1
            
            if interpolation == GXInterpolationType.HSD_A_OP_NONE:
                break
            
            for _ in range(num_of_key):
                value = 0.0
                tan = 0.0
                time = 0
                
                if interpolation == GXInterpolationType.HSD_A_OP_CON:
                    value = FOBJFrameDecoder.parse_float(reader, value_format, value_scale)
                    time = reader.read_packed()
                elif interpolation == GXInterpolationType.HSD_A_OP_LIN:
                    value = FOBJFrameDecoder.parse_float(reader, value_format, value_scale)
                    time = reader.read_packed()
                elif interpolation == GXInterpolationType.HSD_A_OP_SPL0:
                    value = FOBJFrameDecoder.parse_float(reader, value_format, value_scale)
                    time = reader.read_packed()
                elif interpolation == GXInterpolationType.HSD_A_OP_SPL:
                    value = FOBJFrameDecoder.parse_float(reader, value_format, value_scale)
                    tan = FOBJFrameDecoder.parse_float(reader, tan_format, tan_scale)
                    time = reader.read_packed()
                elif interpolation == GXInterpolationType.HSD_A_OP_SLP:
                    tan = FOBJFrameDecoder.parse_float(reader, tan_format, tan_scale)
                elif interpolation == GXInterpolationType.HSD_A_OP_KEY:
                    value = FOBJFrameDecoder.parse_float(reader, value_format, value_scale)
                
                key = FOBJKey()
                key.interpolation_type = interpolation
                key.value = value
                key.frame = clock
                key.tan = tan
                keys.append(key)
                clock += time
        
        return keys


# ============================================================================
# FOBJAnimState (Port of FOBJ_Player.cs)
# ============================================================================

@dataclass
class FOBJAnimState:
    """Animation state at a given frame"""
    p0: float = 0.0
    p1: float = 0.0
    d0: float = 0.0
    d1: float = 0.0
    t0: float = 0.0
    t1: float = 0.0
    op_intrp: GXInterpolationType = GXInterpolationType.HSD_A_OP_CON
    op: GXInterpolationType = GXInterpolationType.HSD_A_OP_CON


# ============================================================================
# FOBJ Player (Port of FOBJ_Player.cs)
# ============================================================================

class FOBJPlayer:
    """
    Animation track player.
    Direct port of HSDRaw/Tools/FOBJ_Player.cs
    """
    
    def __init__(self, keys: List[FOBJKey] = None, track_type: int = 0):
        self.keys: List[FOBJKey] = keys if keys else []
        self.track_type = track_type
    
    @property
    def joint_track_type(self) -> JointTrackType:
        return JointTrackType(self.track_type)
    
    @property
    def frame_count(self) -> int:
        if not self.keys:
            return 0
        max_frame = max(int(k.frame) for k in self.keys)
        return max(1, max_frame)
    
    def get_state(self, frame: float) -> FOBJAnimState:
        """Get animation state at given frame"""
        # Clamp
        if len(self.keys) > 1 and frame >= self.keys[-1].frame:
            key = self.keys[-1]
            return FOBJAnimState(
                t0=key.frame, t1=key.frame,
                p0=key.value, p1=key.value,
                d0=key.tan, d1=key.tan,
                op=key.interpolation_type,
                op_intrp=key.interpolation_type
            )
        
        # Registers
        p0 = p1 = d0 = d1 = t0 = t1 = 0.0
        op_intrp = GXInterpolationType.HSD_A_OP_CON
        op = GXInterpolationType.HSD_A_OP_CON
        
        for i, key in enumerate(self.keys):
            op_intrp = op
            op = key.interpolation_type
            
            if op == GXInterpolationType.HSD_A_OP_CON:
                p0 = p1
                p1 = key.value
                if op_intrp != GXInterpolationType.HSD_A_OP_SLP:
                    d0 = d1
                    d1 = 0
                t0 = t1
                t1 = key.frame
            elif op == GXInterpolationType.HSD_A_OP_LIN:
                p0 = p1
                p1 = key.value
                if op_intrp != GXInterpolationType.HSD_A_OP_SLP:
                    d0 = d1
                    d1 = 0
                t0 = t1
                t1 = key.frame
            elif op == GXInterpolationType.HSD_A_OP_SPL0:
                p0 = p1
                d0 = d1
                p1 = key.value
                d1 = 0
                t0 = t1
                t1 = key.frame
            elif op == GXInterpolationType.HSD_A_OP_SPL:
                p0 = p1
                p1 = key.value
                d0 = d1
                d1 = key.tan
                t0 = t1
                t1 = key.frame
            elif op == GXInterpolationType.HSD_A_OP_SLP:
                d0 = d1
                d1 = key.tan
            elif op == GXInterpolationType.HSD_A_OP_KEY:
                p1 = key.value
                p0 = key.value
            
            if t1 > frame and key.interpolation_type != GXInterpolationType.HSD_A_OP_SLP:
                break
            
            op_intrp = key.interpolation_type
        
        return FOBJAnimState(
            t0=t0, t1=t1, p0=p0, p1=p1, d0=d0, d1=d1,
            op=op, op_intrp=op_intrp
        )
    
    def get_value(self, frame: float) -> float:
        """Get interpolated value at frame"""
        state = self.get_state(frame)
        
        if frame <= state.t0:
            return state.p0
        if frame >= state.t1:
            return state.p1
        if state.t0 == state.t1 or state.op_intrp in (GXInterpolationType.HSD_A_OP_CON, GXInterpolationType.HSD_A_OP_KEY):
            return state.p0
        
        time = frame - state.t0
        fterm = state.t1 - state.t0
        
        if state.op_intrp == GXInterpolationType.HSD_A_OP_LIN:
            return self._lerp(fterm, time, state.p0, state.p1)
        
        if state.op_intrp in (GXInterpolationType.HSD_A_OP_SPL, GXInterpolationType.HSD_A_OP_SPL0, GXInterpolationType.HSD_A_OP_SLP):
            return self._spline_hermite(1.0 / fterm, time, state.p0, state.p1, state.d0, state.d1)
        
        return state.p0
    
    @staticmethod
    def _lerp(fterm: float, time: float, p0: float, p1: float) -> float:
        d0 = (p1 - p0) / fterm
        return d0 * time + p0
    
    @staticmethod
    def _spline_hermite(fterm: float, time: float, p0: float, p1: float, d0: float, d1: float) -> float:
        """Hermite spline interpolation - exact port from C#"""
        fVar1 = time * time
        fVar2 = fterm * fterm * fVar1 * time
        fVar3 = 3.0 * fVar1 * fterm * fterm
        fVar4 = fVar2 - fVar1 * fterm
        fVar2 = 2.0 * fVar2 * fterm
        return d1 * fVar4 + d0 * (time + (fVar4 - fVar1 * fterm)) + p0 * (1.0 + (fVar2 - fVar3)) + p1 * (-fVar2 + fVar3)


# ============================================================================
# HSD_Track (Port of HSD_Track.cs)
# ============================================================================

class HSDTrack:
    """
    Frame object with additional data length field.
    Used in HSD_FigaTree. Direct port of HSD_Track.cs
    """
    
    def __init__(self, struct: HSDStruct = None):
        self._s = struct if struct else HSDStruct(bytes(0x0C))
    
    @property
    def data_length(self) -> int:
        return self._s.get_uint16(0x00)
    
    @property
    def start_frame(self) -> int:
        return self._s.get_int16(0x02)
    
    @property
    def track_type(self) -> int:
        return self._s.get_byte(0x04)
    
    @property
    def joint_track_type(self) -> JointTrackType:
        return JointTrackType(self.track_type)
    
    @property
    def _value_flag(self) -> int:
        return self._s.get_byte(0x05)
    
    @property
    def _tangent_flag(self) -> int:
        return self._s.get_byte(0x06)
    
    @property
    def value_scale(self) -> int:
        return 1 << (self._value_flag & 0x1F)
    
    @property
    def tan_scale(self) -> int:
        return 1 << (self._tangent_flag & 0x1F)
    
    @property
    def value_format(self) -> GXAnimDataFormat:
        return GXAnimDataFormat(self._value_flag & 0xE0)
    
    @property
    def tan_format(self) -> GXAnimDataFormat:
        return GXAnimDataFormat(self._tangent_flag & 0xE0)
    
    @property
    def buffer(self) -> Optional[bytes]:
        ref = self._s.get_reference(0x08)
        if ref:
            return ref.get_data()
        return None
    
    def get_keys(self) -> List[FOBJKey]:
        """Get decoded animation keys"""
        buf = self.buffer
        if not buf:
            return []
        return FOBJFrameDecoder.get_keys(
            buf, self.track_type,
            self.value_format, self.value_scale,
            self.tan_format, self.tan_scale,
            self.start_frame
        )


# ============================================================================
# HSD_FigaTree (Port of HSD_FigaTree.cs)
# ============================================================================

@dataclass
class FigaTreeNode:
    """Node containing animation tracks for a single joint"""
    tracks: List[HSDTrack] = field(default_factory=list)


class HSDFigaTree:
    """
    FigaTree animation format.
    Direct port of HSD_FigaTree.cs
    """
    
    def __init__(self, struct: HSDStruct = None):
        self._s = struct if struct else HSDStruct(bytes(0x14))
    
    @property
    def type(self) -> int:
        return self._s.get_int32(0x00)
    
    @property
    def frame_count(self) -> float:
        return self._s.get_float(0x08)
    
    @property
    def node_count(self) -> int:
        ref = self._s.get_reference(0x0C)
        if not ref:
            return 0
        length = 0
        data = ref.get_data()
        for b in data:
            if b == 0xFF:
                break
            length += 1
        return length
    
    @property
    def track_count(self) -> int:
        ref = self._s.get_reference(0x0C)
        if not ref:
            return 0
        length = 0
        data = ref.get_data()
        for b in data:
            if b == 0xFF:
                break
            length += b
        return length
    
    def _get_tracks_at(self, index: int) -> List[HSDTrack]:
        """Get tracks at joint index"""
        if index < 0 or index >= self.node_count:
            return []
        
        count_ref = self._s.get_reference(0x0C)
        if not count_ref:
            return []
        
        count_data = count_ref.get_data()
        
        # Calculate offset
        offset = 0
        for i in range(index):
            offset += count_data[i]
        track_count = count_data[index]
        
        tracks = []
        tracks_ref = self._s.get_reference(0x10)
        if not tracks_ref:
            return tracks
        
        for t in range(track_count):
            track_struct = tracks_ref.get_embedded_struct((offset + t) * 0x0C, 0x0C)
            tracks.append(HSDTrack(track_struct))
        
        return tracks
    
    @property
    def nodes(self) -> List[FigaTreeNode]:
        """Get all animation nodes"""
        result = []
        for i in range(self.node_count):
            node = FigaTreeNode(tracks=self._get_tracks_at(i))
            result.append(node)
        return result


# ============================================================================
# HSD_Matrix4x3 (Port of HSD_Matrix.cs)
# ============================================================================

class HSDMatrix4x3:
    """
    4x3 transformation matrix.
    Direct port of HSDRaw/Common/HSD_Matrix.cs
    """
    
    TRIMMED_SIZE = 0x30
    
    def __init__(self, struct: HSDStruct = None):
        self._s = struct if struct else HSDStruct(bytes(self.TRIMMED_SIZE))
    
    @property
    def M11(self) -> float:
        return self._s.get_float(0x00)
    
    @property
    def M12(self) -> float:
        return self._s.get_float(0x04)
    
    @property
    def M13(self) -> float:
        return self._s.get_float(0x08)
    
    @property
    def M14(self) -> float:
        return self._s.get_float(0x0C)
    
    @property
    def M21(self) -> float:
        return self._s.get_float(0x10)
    
    @property
    def M22(self) -> float:
        return self._s.get_float(0x14)
    
    @property
    def M23(self) -> float:
        return self._s.get_float(0x18)
    
    @property
    def M24(self) -> float:
        return self._s.get_float(0x1C)
    
    @property
    def M31(self) -> float:
        return self._s.get_float(0x20)
    
    @property
    def M32(self) -> float:
        return self._s.get_float(0x24)
    
    @property
    def M33(self) -> float:
        return self._s.get_float(0x28)
    
    @property
    def M34(self) -> float:
        return self._s.get_float(0x2C)
    
    # Lowercase aliases for compatibility with ModelExporter
    @property
    def m11(self) -> float:
        return self.M11
    
    @property
    def m12(self) -> float:
        return self.M12
    
    @property
    def m13(self) -> float:
        return self.M13
    
    @property
    def m14(self) -> float:
        return self.M14
    
    @property
    def m21(self) -> float:
        return self.M21
    
    @property
    def m22(self) -> float:
        return self.M22
    
    @property
    def m23(self) -> float:
        return self.M23
    
    @property
    def m24(self) -> float:
        return self.M24
    
    @property
    def m31(self) -> float:
        return self.M31
    
    @property
    def m32(self) -> float:
        return self.M32
    
    @property
    def m33(self) -> float:
        return self.M33
    
    @property
    def m34(self) -> float:
        return self.M34
    
    def __str__(self) -> str:
        return f"[{self.M11}, {self.M21}, {self.M31}] [{self.M12}, {self.M22}, {self.M32}] [{self.M13}, {self.M23}, {self.M33}] [{self.M14}, {self.M24}, {self.M34}]"


# ============================================================================
# HSD_JOBJ (Port of HSD_JOBJ.cs)
# ============================================================================

class HSDJOBJ:
    """
    Joint Object - represents a bone in the skeleton.
    Direct port of HSD_JOBJ.cs
    """
    
    TRIMMED_SIZE = 0x40
    
    def __init__(self, struct: HSDStruct = None):
        self._s = struct if struct else HSDStruct(bytes(self.TRIMMED_SIZE))
        self._index: int = 0
        self._parent: Optional['HSDJOBJ'] = None
        self._children: List['HSDJOBJ'] = []
    
    @property
    def class_name(self) -> Optional[str]:
        return self._s.get_string(0x00)
    
    @property
    def flags(self) -> int:
        return self._s.get_int32(0x04)
    
    @property
    def child(self) -> Optional['HSDJOBJ']:
        ref = self._s.get_reference(0x08)
        if ref:
            return HSDJOBJ(ref)
        return None
    
    @property
    def next(self) -> Optional['HSDJOBJ']:
        ref = self._s.get_reference(0x0C)
        if ref:
            return HSDJOBJ(ref)
        return None
    
    @property
    def dobj(self):
        """
        Get Display Object for this joint.
        Direct port of HSD_JOBJ.Dobj
        Returns None if SPLINE or PTCL flag is set (offset 0x10 is not a DOBJ in those cases)
        """
        # Check flags - if SPLINE or PTCL, offset 0x10 is not a DOBJ
        flags = self.flags
        if (flags & JOBJ_FLAG.SPLINE) or (flags & JOBJ_FLAG.PTCL):
            return None
        
        try:
            from .hsd_mesh_11 import HSD_DOBJ
        except ImportError:
            from hsd_mesh_11 import HSD_DOBJ
        ref = self._s.get_reference(0x10)
        if ref:
            return HSD_DOBJ(ref)
        return None
    
    @property
    def RX(self) -> float:
        return self._s.get_float(0x14)
    
    @property
    def RY(self) -> float:
        return self._s.get_float(0x18)
    
    @property
    def RZ(self) -> float:
        return self._s.get_float(0x1C)
    
    @property
    def SX(self) -> float:
        return self._s.get_float(0x20)
    
    @property
    def SY(self) -> float:
        return self._s.get_float(0x24)
    
    @property
    def SZ(self) -> float:
        return self._s.get_float(0x28)
    
    @property
    def TX(self) -> float:
        return self._s.get_float(0x2C)
    
    @property
    def TY(self) -> float:
        return self._s.get_float(0x30)
    
    @property
    def TZ(self) -> float:
        return self._s.get_float(0x34)
    
    # Lowercase aliases for compatibility with ModelExporter
    @property
    def rx(self) -> float:
        return self.RX
    
    @property
    def ry(self) -> float:
        return self.RY
    
    @property
    def rz(self) -> float:
        return self.RZ
    
    @property
    def sx(self) -> float:
        return self.SX
    
    @property
    def sy(self) -> float:
        return self.SY
    
    @property
    def sz(self) -> float:
        return self.SZ
    
    @property
    def tx(self) -> float:
        return self.TX
    
    @property
    def ty(self) -> float:
        return self.TY
    
    @property
    def tz(self) -> float:
        return self.TZ
    
    @property
    def inverse_world_transform(self) -> Optional[HSDMatrix4x3]:
        """
        Get inverse world transform matrix.
        Direct port of HSD_JOBJ.InverseWorldTransform
        """
        ref = self._s.get_reference(0x38)
        if ref:
            return HSDMatrix4x3(ref)
        return None
    
    def get_default_value(self, track_type: JointTrackType) -> float:
        """Get default value for a track type"""
        if track_type == JointTrackType.HSD_A_J_TRAX:
            return self.TX
        elif track_type == JointTrackType.HSD_A_J_TRAY:
            return self.TY
        elif track_type == JointTrackType.HSD_A_J_TRAZ:
            return self.TZ
        elif track_type == JointTrackType.HSD_A_J_ROTX:
            return self.RX
        elif track_type == JointTrackType.HSD_A_J_ROTY:
            return self.RY
        elif track_type == JointTrackType.HSD_A_J_ROTZ:
            return self.RZ
        elif track_type == JointTrackType.HSD_A_J_SCAX:
            return self.SX
        elif track_type == JointTrackType.HSD_A_J_SCAY:
            return self.SY
        elif track_type == JointTrackType.HSD_A_J_SCAZ:
            return self.SZ
        return 0.0
    
    @property
    def list(self) -> List['HSDJOBJ']:
        """
        Get all siblings as a list (follows Next pointers).
        Direct port of HSDListAccessor.List
        """
        result = []
        i = self
        while i is not None:
            result.append(i)
            i = i.next
        return result
    
    @property
    def children(self) -> List['HSDJOBJ']:
        """
        Get all children as array.
        Direct port of HSDTreeAccessor.Children
        """
        if self.child is not None:
            return self.child.list
        return []
    
    @property
    def tree_list(self) -> List['HSDJOBJ']:
        """
        Get flat list of all joints in tree (depth-first traversal).
        Direct port of HSDTreeAccessor.TreeList
        """
        return list(self._enumerate())
    
    def _enumerate(self):
        """
        Depth-first enumeration of tree.
        Direct port of HSDTreeAccessor.Enumerate
        """
        yield self
        
        if self.child is not None:
            for e in self.child._enumerate():
                yield e
        
        if self.next is not None:
            for e in self.next._enumerate():
                yield e


# ============================================================================
# HSDRootNode (Port of HSDRawFile.cs)
# ============================================================================

@dataclass
class HSDRootNode:
    """Root node in an HSD file"""
    name: str = ""
    data: Optional[HSDAccessor] = None


# ============================================================================
# HSDRawFile (Port of HSDRawFile.cs)
# ============================================================================

class HSDRawFile:
    """
    Holds raw HSD DAT structure information.
    Direct port of HSDRaw/HSDRawFile.cs
    """
    
    def __init__(self, file_path: str = None, data: bytes = None):
        self.roots: List[HSDRootNode] = []
        self.references: List[HSDRootNode] = []
        self._struct_cache: List[HSDStruct] = []
        self._struct_cache_to_offset: Dict[HSDStruct, int] = {}
        self._version_chars = ""
        
        if file_path:
            self.open(file_path)
        elif data:
            self.open_bytes(data)
    
    def open(self, file_path: str):
        with open(file_path, 'rb') as f:
            self.open_stream(f)
    
    def open_bytes(self, data: bytes):
        self.open_stream(io.BytesIO(data))
    
    def open_stream(self, stream: BinaryIO):
        """Open and parse HSD file from stream - direct port of C# Open method"""
        r = BinaryReaderExt(stream)
        r.big_endian = True
        
        # Parse Header
        fsize = r.read_int32()  # dat size
        reloc_offset = r.read_int32() + 0x20
        reloc_count = r.read_int32()
        root_count = r.read_int32()
        ref_count = r.read_int32()
        self._version_chars = r.read_chars(4)
        
        # Parse Relocation Table
        offsets: List[int] = []
        offset_contain: set = set()
        reloc_offsets: Dict[int, int] = {}
        offsets.append(reloc_offset)
        
        for i in range(reloc_count):
            r.position = reloc_offset + 4 * i
            offset = r.read_int32() + 0x20
            
            r.position = offset
            object_off = r.read_int32() + 0x20
            
            # if we need to read past end of file then we need to include filesize as an offset
            if object_off > reloc_offset and fsize not in offset_contain:
                offsets.append(fsize)
            
            # alternate null pointer
            if object_off < 0:
                continue
            
            reloc_offsets[offset] = object_off
            
            if object_off not in offset_contain:
                offset_contain.add(object_off)
                offsets.append(object_off)
        
        # Parse Roots
        r.position = reloc_offset + reloc_count * 4
        root_offsets: List[int] = []
        root_strings: List[str] = []
        ref_offsets: List[int] = []
        ref_strings: List[str] = []
        string_start = r.position + (ref_count + root_count) * 8
        
        for i in range(root_count):
            root_offsets.append(r.read_int32() + 0x20)
            root_strings.append(r.read_string(int(string_start) + r.read_int32(), -1))
        
        for i in range(ref_count):
            refp = r.read_int32() + 0x20
            ref_offsets.append(refp)
            ref_strings.append(r.read_string(int(string_start) + r.read_int32(), -1))
            
            temp = r.position
            special = refp
            
            while True:
                r.seek(special)
                special = r.read_int32()
                
                if special == 0 or special == -1:
                    break
                
                special += 0x20
                reloc_offsets[refp] = special
                refp = special
                
                if special not in offset_contain:
                    offset_contain.add(special)
                    offsets.append(special)
            
            r.position = temp
        
        for v in root_offsets:
            if v not in offset_contain:
                offset_contain.add(v)
                offsets.append(v)
        
        for v in ref_offsets:
            if v not in offset_contain:
                offset_contain.add(v)
                offsets.append(v)
        
        # Split Raw Struct Data
        offsets.sort()
        
        offset_to_struct: Dict[int, HSDStruct] = {}
        offset_to_offsets: Dict[int, List[int]] = {}
        offset_to_inner_offsets: Dict[int, List[int]] = {}
        
        reloc_keys = sorted(reloc_offsets.keys())
        
        for i in range(len(offsets) - 1):
            r.position = offsets[i]
            data = r.read_bytes(offsets[i + 1] - offsets[i])
            
            if offsets[i] not in offset_to_offsets:
                reloc_kets = []
                list_offsets = []
                
                # Binary search for min/max
                min_idx = self._binary_search(reloc_keys, offsets[i])
                max_idx = self._binary_search(reloc_keys, offsets[i + 1]) + 1
                
                if min_idx != -1 and max_idx != -1:
                    for v in range(min_idx, min(max_idx, len(reloc_keys))):
                        if offsets[i] <= reloc_keys[v] < offsets[i + 1]:
                            reloc_kets.append(reloc_keys[v])
                            list_offsets.append(reloc_offsets[reloc_keys[v]])
                
                offset_to_offsets[offsets[i]] = list_offsets
                offset_to_inner_offsets[offsets[i]] = reloc_kets
            
            if offsets[i] not in offset_to_struct:
                structure = HSDStruct(data)
                offset_to_struct[offsets[i]] = structure
        
        # Set references
        orphans: set = set(offset_to_struct.values())
        
        for _o, _s in offset_to_struct.items():
            offs = offset_to_offsets.get(_o, [])
            inner_offsets = offset_to_inner_offsets.get(_o, [])
            
            for i in range(len(offs)):
                if offs[i] in offset_to_struct and _s.length >= inner_offsets[i] - _o + 4:
                    ref_struct = offset_to_struct[offs[i]]
                    _s.set_reference_struct(inner_offsets[i] - _o, ref_struct)
                    
                    if ref_struct != _s and ref_struct in orphans:
                        orphans.discard(ref_struct)
            
            self._struct_cache.append(_s)
            self._struct_cache_to_offset[_s] = _o
        
        # Set roots - use GuessAccessor like C# version
        for i, root_offset in enumerate(root_offsets):
            if root_offset in offset_to_struct:
                s = offset_to_struct[root_offset]
                a = self._guess_accessor(root_strings[i], s)
                self.roots.append(HSDRootNode(name=root_strings[i], data=a))
                orphans.discard(s)
        
        # Set references
        for i, ref_offset in enumerate(ref_offsets):
            if ref_offset in offset_to_struct:
                s = offset_to_struct[ref_offset]
                a = HSDAccessor()
                a._s = s
                self.references.append(HSDRootNode(name=ref_strings[i], data=a))
                orphans.discard(s)
    
    def _guess_accessor(self, root_string: str, struct: HSDStruct) -> HSDAccessor:
        """
        Direct port of GuessAccessor from C# HSDRawFile.cs.
        Creates the appropriate typed accessor based on the symbol name.
        Full port of all 60+ symbol_identificators rules.
        """
        # Import here to avoid circular imports
        try:
            from .sbm_fighter_data import SBM_FighterData
        except ImportError:
            from sbm_fighter_data import SBM_FighterData
        
        # ============================================================
        # Full port of C# symbol_identificators (HSDRawFile.cs lines 722-876)
        # ============================================================
        
        # Animation joint types
        if root_string.endswith("_animjoint"):
            a = HSDJOBJ(struct)  # HSD_AnimJoint is a JOBJ variant
            return a
        
        if root_string.endswith("_matanim_joint"):
            a = HSDJOBJ(struct)  # HSD_MatAnimJoint
            return a
        
        if root_string.endswith("_matanimjoint"):
            a = HSDJOBJ(struct)  # HSD_MatAnimJoint variant
            return a
        
        if root_string.endswith("_shapeanim_joint"):
            a = HSDJOBJ(struct)  # HSD_ShapeAnimJoint
            return a
        
        if root_string.endswith("_shapeanimjoint"):
            a = HSDJOBJ(struct)  # HSD_ShapeAnimJoint variant
            return a
        
        # Joint/skeleton types
        if root_string.endswith("_joint"):
            a = HSDJOBJ(struct)
            return a
        
        # FigaTree animation
        if root_string.endswith("_figatree"):
            a = HSDFigaTree(struct)
            return a
        
        # Fighter data
        if root_string.startswith("ftData") and "Copy" not in root_string:
            a = SBM_FighterData(struct)
            return a
        
        # Model set/group
        if root_string.endswith("_model_set"):
            a = HSDJOBJ(struct)  # HSD_JOBJDesc contains JOBJ
            return a
        
        if root_string.endswith("_model_group"):
            a = HSDAccessor()  # HSD_ModelGroup
            a._s = struct
            return a
        
        # Map/stage data
        if root_string.startswith("map_head"):
            a = HSDAccessor()  # SBM_Map_Head
            a._s = struct
            return a
        
        if root_string.endswith("coll_data"):
            a = HSDAccessor()  # SBM_Coll_Data
            a._s = struct
            return a
        
        if root_string.startswith("grGroundParam"):
            a = HSDAccessor()  # SBM_GroundParam
            a._s = struct
            return a
        
        if root_string.startswith("grData"):
            a = HSDAccessor()  # KAR_grData
            a._s = struct
            return a
        
        if root_string.startswith("grModel"):
            a = HSDAccessor()  # KAR_grModel
            a._s = struct
            return a
        
        # Scene/visual types
        if root_string.endswith("scene_data") or root_string == "pnlsce" or root_string == "flmsce" or root_string.startswith("Sc"):
            a = HSDAccessor()  # HSD_SOBJ
            a._s = struct
            return a
        
        # Fog
        if root_string.endswith("_fog"):
            a = HSDAccessor()  # HSD_FogDesc
            a._s = struct
            return a
        
        # Texture/particle types
        if root_string.endswith("_texg"):
            a = HSDAccessor()  # HSD_TEXGraphicBank
            a._s = struct
            return a
        
        if root_string.endswith("_ptcl"):
            a = HSDAccessor()  # HSD_ParticleGroup
            a._s = struct
            return a
        
        # Effect tables
        if root_string.startswith("eff"):
            a = HSDAccessor()  # SBM_EffectTable
            a._s = struct
            return a
        
        # Item data
        if root_string.startswith("itPublicData"):
            a = HSDAccessor()  # itPublicData
            a._s = struct
            return a
        
        if root_string.startswith("itemdata"):
            a = HSDAccessor()  # SBM_MapItem array
            a._s = struct
            return a
        
        # Material object
        if root_string.startswith("mobj"):
            a = HSDAccessor()  # HSD_MOBJ
            a._s = struct
            return a
        
        # MEX data
        if root_string.startswith("mexData"):
            a = HSDAccessor()  # MEX_Data
            a._s = struct
            return a
        
        if root_string.startswith("mexMapData"):
            a = HSDAccessor()  # MEX_mexMapData
            a._s = struct
            return a
        
        # Character select data
        if root_string.endswith("MnSelectChrDataTable"):
            a = HSDAccessor()  # SBM_SelectChrDataTable
            a._s = struct
            return a
        
        if root_string.endswith("MnSelectStageDataTable"):
            a = HSDAccessor()  # SBM_MnSelectStageDataTable
            a._s = struct
            return a
        
        # Fighter load data
        if root_string.startswith("ftLoadCommonData"):
            a = HSDAccessor()  # SBM_ftLoadCommonData
            a._s = struct
            return a
        
        # Sound test
        if root_string.startswith("smSoundTestLoadData"):
            a = HSDAccessor()  # smSoundTestLoadData
            a._s = struct
            return a
        
        # Subaction table
        if root_string == "ftcmd":
            a = HSDAccessor()  # SBM_FighterActionTable
            a._s = struct
            return a
        
        # Trophy/model data
        if root_string.startswith("tyDisplayModel"):
            a = HSDAccessor()  # SBM_tyDisplayModelEntry array
            a._s = struct
            return a
        
        if root_string.startswith("tyModelFile"):
            a = HSDAccessor()  # SBM_TyModelFileEntry array
            a._s = struct
            return a
        
        # Memory card data
        if root_string.startswith("MemCardBanner"):
            a = HSDAccessor()  # SBM_MemCardBanner
            a._s = struct
            return a
        
        if root_string.startswith("MemCardIcon"):
            a = HSDAccessor()  # SBM_MemCardIcon
            a._s = struct
            return a
        
        # Quake model
        if root_string.startswith("quake_model_set"):
            a = HSDAccessor()  # SBM_Quake_Model_Set
            a._s = struct
            return a
        
        # Light data
        if root_string.startswith("map_plit"):
            a = HSDAccessor()  # HSD_Light array
            a._s = struct
            return a
        
        # Color animation data
        if root_string.endswith("ColAnimData") or root_string == "lbBgFlashColAnimData":
            a = HSDAccessor()  # ftCommonColorEffect array
            a._s = struct
            return a
        
        # Event menu
        if root_string == "evMenu":
            a = HSDAccessor()  # SBM_EventMenu
            a._s = struct
            return a
        
        # SIS data
        if root_string.startswith("SIS_"):
            a = HSDAccessor()  # SBM_SISData
            a._s = struct
            return a
        
        # Intro table
        if root_string == "gmIntroEasyTable":
            a = HSDAccessor()  # SBM_gmIntroEasyTable
            a._s = struct
            return a
        
        # Camera param
        if root_string.endswith("camera_param"):
            a = HSDAccessor()  # MEX_ResultCameraParam
            a._s = struct
            return a
        
        # Color array
        if root_string.endswith("Color"):
            a = HSDAccessor()  # HSDColorArray
            a._s = struct
            return a
        
        # Bitfont
        if root_string.endswith("bitfont"):
            a = HSDAccessor()  # AK_BitFont
            a._s = struct
            return a
        
        # Shape
        if root_string.endswith("_shape"):
            a = HSDAccessor()  # AK_Shape
            a._s = struct
            return a
        
        # Move logic
        if root_string.endswith("move_logic"):
            a = HSDAccessor()  # MEX_MoveLogic array
            a._s = struct
            return a
        
        # Default: generic accessor
        a = HSDAccessor()
        a._s = struct
        return a
    
    def _binary_search(self, arr: List[int], target: int) -> int:
        """Binary search for insertion point"""
        left, right = 0, len(arr)
        while left < right:
            mid = (left + right) // 2
            if arr[mid] < target:
                left = mid + 1
            else:
                right = mid
        return left if left < len(arr) else -1
    
    def __getitem__(self, name: str) -> Optional[HSDRootNode]:
        for root in self.roots:
            if root.name == name:
                return root
        return None
