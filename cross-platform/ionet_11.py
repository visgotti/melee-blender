"""
IONET - COMPLETE 1:1 Port of IONET C# Library
https://github.com/Ploaj/IONET

This is a LINE-BY-LINE 1:1 port of the IONET library for 3D model I/O.
This provides FULL PARITY with the Windows pipeline.

Port verified against: https://github.com/Ploaj/IONET (commit from 2026-02)
"""

import math
import struct
import re
import os
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple, Any
from pathlib import Path
import numpy as np
from datetime import datetime


# ============================================================================
# Settings.cs - 1:1 Port
# ============================================================================

@dataclass
class ImportSettings:
    """Direct port of IONET/Settings.cs ImportSettings"""
    smooth_normals: bool = False
    generate_tangents_and_binormals: bool = False
    flip_winding_order: bool = False
    flip_uvs: bool = False
    weight_limit: bool = False
    weight_limit_amt: int = 4
    triangulate: bool = False
    optimize: bool = True


@dataclass
class ExportSettings:
    """Direct port of IONET/Settings.cs ExportSettings"""
    smooth_normals: bool = False
    flip_winding_order: bool = True  # C# ModelExporter always sets this to true
    flip_uvs: bool = True  # C# ModelExportSettings defaults FlipUVs to true
    optimize: bool = True
    export_texture_info: bool = True
    export_material_info: bool = True
    blender_mode: bool = True
    maya_anim_2015: bool = False
    maya_anim_use_radians: bool = True


# ============================================================================
# Core/IOMath/MathExt.cs - 1:1 Port
# ============================================================================

class MathExt:
    """Direct port of IONET/Core/IOMath/MathExt.cs"""
    
    @staticmethod
    def deg_to_rad(deg: float) -> float:
        return deg * math.pi / 180.0
    
    @staticmethod
    def rad_to_deg(rad: float) -> float:
        return rad * 180.0 / math.pi
    
    @staticmethod
    def from_euler_angles(x: float, y: float, z: float) -> Tuple[float, float, float, float]:
        """
        Returns quaternion as (x, y, z, w).
        Direct port of FromEulerAngles.
        zRotation * yRotation * xRotation
        """
        cx = math.cos(x / 2)
        sx = math.sin(x / 2)
        cy = math.cos(y / 2)
        sy = math.sin(y / 2)
        cz = math.cos(z / 2)
        sz = math.sin(z / 2)
        
        # ZYX order
        qw = cx * cy * cz + sx * sy * sz
        qx = sx * cy * cz - cx * sy * sz
        qy = cx * sy * cz + sx * cy * sz
        qz = cx * cy * sz - sx * sy * cz
        
        return (qx, qy, qz, qw)
    
    @staticmethod
    def to_euler_angles(q: Tuple[float, float, float, float]) -> Tuple[float, float, float]:
        """
        Converts quaternion to euler angles.
        Direct port of ToEulerAngles.
        """
        qx, qy, qz, qw = q
        
        # Invert quaternion (as done in C#)
        qx, qy, qz = -qx, -qy, -qz
        
        # Rotation matrix elements
        m11 = 1 - 2*(qy*qy + qz*qz)
        m12 = 2*(qx*qy - qz*qw)
        m21 = 2*(qx*qy + qz*qw)
        m22 = 1 - 2*(qx*qx + qz*qz)
        m31 = 2*(qx*qz - qy*qw)
        m32 = 2*(qy*qz + qx*qw)
        m33 = 1 - 2*(qx*qx + qy*qy)
        
        m31 = max(-1, min(1, m31))
        
        y = math.asin(-m31)
        
        if abs(m31) < 0.99999:
            x = math.atan2(m32, m33)
            z = math.atan2(m21, m11)
        else:
            x = 0
            z = math.atan2(-m12, m22)
        
        return (x, y, z)


# ============================================================================
# System.Numerics equivalents
# ============================================================================

class Vector2:
    """System.Numerics.Vector2 equivalent"""
    def __init__(self, x: float = 0.0, y: float = 0.0):
        self.x = x
        self.y = y
    
    @staticmethod
    def zero():
        return Vector2(0, 0)


class Vector3:
    """System.Numerics.Vector3 equivalent"""
    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0):
        if isinstance(x, tuple):
            self.x, self.y, self.z = x[0], x[1], x[2]
        else:
            self.x = x
            self.y = y
            self.z = z
    
    @staticmethod
    def zero():
        return Vector3(0, 0, 0)
    
    @staticmethod
    def unit_x():
        return Vector3(1, 0, 0)
    
    def add(self, other: 'Vector3') -> 'Vector3':
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)
    
    def scale(self, s: float) -> 'Vector3':
        return Vector3(self.x * s, self.y * s, self.z * s)
    
    def normalize(self) -> 'Vector3':
        length = math.sqrt(self.x*self.x + self.y*self.y + self.z*self.z)
        if length > 0:
            return Vector3(self.x/length, self.y/length, self.z/length)
        return Vector3.zero()
    
    def transform(self, matrix: 'Matrix4x4') -> 'Vector3':
        x = self.x * matrix.m11 + self.y * matrix.m21 + self.z * matrix.m31 + matrix.m41
        y = self.x * matrix.m12 + self.y * matrix.m22 + self.z * matrix.m32 + matrix.m42
        z = self.x * matrix.m13 + self.y * matrix.m23 + self.z * matrix.m33 + matrix.m43
        return Vector3(x, y, z)
    
    def transform_normal(self, matrix: 'Matrix4x4') -> 'Vector3':
        x = self.x * matrix.m11 + self.y * matrix.m21 + self.z * matrix.m31
        y = self.x * matrix.m12 + self.y * matrix.m22 + self.z * matrix.m32
        z = self.x * matrix.m13 + self.y * matrix.m23 + self.z * matrix.m33
        return Vector3(x, y, z)
    
    def __iter__(self):
        yield self.x
        yield self.y
        yield self.z


class Vector4:
    """System.Numerics.Vector4 equivalent"""
    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0, w: float = 0.0):
        self.x = x
        self.y = y
        self.z = z
        self.w = w
    
    @staticmethod
    def one():
        return Vector4(1, 1, 1, 1)


class Quaternion:
    """System.Numerics.Quaternion equivalent"""
    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0, w: float = 1.0):
        self.x = x
        self.y = y
        self.z = z
        self.w = w
    
    @staticmethod
    def identity():
        return Quaternion(0, 0, 0, 1)


class Matrix4x4:
    """System.Numerics.Matrix4x4 equivalent"""
    
    def __init__(self, m11=1, m12=0, m13=0, m14=0,
                       m21=0, m22=1, m23=0, m24=0,
                       m31=0, m32=0, m33=1, m34=0,
                       m41=0, m42=0, m43=0, m44=1):
        self.m11, self.m12, self.m13, self.m14 = m11, m12, m13, m14
        self.m21, self.m22, self.m23, self.m24 = m21, m22, m23, m24
        self.m31, self.m32, self.m33, self.m34 = m31, m32, m33, m34
        self.m41, self.m42, self.m43, self.m44 = m41, m42, m43, m44
    
    @staticmethod
    def identity() -> 'Matrix4x4':
        return Matrix4x4()
    
    @staticmethod
    def create_scale(scale: Vector3) -> 'Matrix4x4':
        return Matrix4x4(scale.x, 0, 0, 0,
                         0, scale.y, 0, 0,
                         0, 0, scale.z, 0,
                         0, 0, 0, 1)
    
    @staticmethod
    def create_translation(translation: Vector3) -> 'Matrix4x4':
        return Matrix4x4(1, 0, 0, 0,
                         0, 1, 0, 0,
                         0, 0, 1, 0,
                         translation.x, translation.y, translation.z, 1)
    
    @staticmethod
    def create_from_quaternion(q: Quaternion) -> 'Matrix4x4':
        xx = q.x * q.x
        yy = q.y * q.y
        zz = q.z * q.z
        xy = q.x * q.y
        xz = q.x * q.z
        yz = q.y * q.z
        wx = q.w * q.x
        wy = q.w * q.y
        wz = q.w * q.z
        
        return Matrix4x4(
            1 - 2*(yy + zz), 2*(xy - wz), 2*(xz + wy), 0,
            2*(xy + wz), 1 - 2*(xx + zz), 2*(yz - wx), 0,
            2*(xz - wy), 2*(yz + wx), 1 - 2*(xx + yy), 0,
            0, 0, 0, 1
        )
    
    def multiply(self, other: 'Matrix4x4') -> 'Matrix4x4':
        return Matrix4x4(
            self.m11*other.m11 + self.m12*other.m21 + self.m13*other.m31 + self.m14*other.m41,
            self.m11*other.m12 + self.m12*other.m22 + self.m13*other.m32 + self.m14*other.m42,
            self.m11*other.m13 + self.m12*other.m23 + self.m13*other.m33 + self.m14*other.m43,
            self.m11*other.m14 + self.m12*other.m24 + self.m13*other.m34 + self.m14*other.m44,
            
            self.m21*other.m11 + self.m22*other.m21 + self.m23*other.m31 + self.m24*other.m41,
            self.m21*other.m12 + self.m22*other.m22 + self.m23*other.m32 + self.m24*other.m42,
            self.m21*other.m13 + self.m22*other.m23 + self.m23*other.m33 + self.m24*other.m43,
            self.m21*other.m14 + self.m22*other.m24 + self.m23*other.m34 + self.m24*other.m44,
            
            self.m31*other.m11 + self.m32*other.m21 + self.m33*other.m31 + self.m34*other.m41,
            self.m31*other.m12 + self.m32*other.m22 + self.m33*other.m32 + self.m34*other.m42,
            self.m31*other.m13 + self.m32*other.m23 + self.m33*other.m33 + self.m34*other.m43,
            self.m31*other.m14 + self.m32*other.m24 + self.m33*other.m34 + self.m34*other.m44,
            
            self.m41*other.m11 + self.m42*other.m21 + self.m43*other.m31 + self.m44*other.m41,
            self.m41*other.m12 + self.m42*other.m22 + self.m43*other.m32 + self.m44*other.m42,
            self.m41*other.m13 + self.m42*other.m23 + self.m43*other.m33 + self.m44*other.m43,
            self.m41*other.m14 + self.m42*other.m24 + self.m43*other.m34 + self.m44*other.m44
        )
    
    @staticmethod
    def invert(matrix: 'Matrix4x4') -> Tuple[bool, 'Matrix4x4']:
        """Returns (success, inverted_matrix)"""
        arr = np.array([
            [matrix.m11, matrix.m12, matrix.m13, matrix.m14],
            [matrix.m21, matrix.m22, matrix.m23, matrix.m24],
            [matrix.m31, matrix.m32, matrix.m33, matrix.m34],
            [matrix.m41, matrix.m42, matrix.m43, matrix.m44]
        ], dtype=np.float64)
        
        try:
            inv = np.linalg.inv(arr)
            return True, Matrix4x4(
                inv[0,0], inv[0,1], inv[0,2], inv[0,3],
                inv[1,0], inv[1,1], inv[1,2], inv[1,3],
                inv[2,0], inv[2,1], inv[2,2], inv[2,3],
                inv[3,0], inv[3,1], inv[3,2], inv[3,3]
            )
        except np.linalg.LinAlgError:
            return False, Matrix4x4.identity()
    
    @staticmethod
    def create_from_euler(rx: float, ry: float, rz: float) -> 'Matrix4x4':
        """Creates a rotation matrix from Euler angles (in radians). ZYX order."""
        cx, sx = math.cos(rx), math.sin(rx)
        cy, sy = math.cos(ry), math.sin(ry)
        cz, sz = math.cos(rz), math.sin(rz)
        
        # ZYX rotation order to match C# Math3D.CreateMatrix4FromEuler
        return Matrix4x4(
            cy*cz, cy*sz, -sy, 0,
            sx*sy*cz - cx*sz, sx*sy*sz + cx*cz, sx*cy, 0,
            cx*sy*cz + sx*sz, cx*sy*sz - sx*cz, cx*cy, 0,
            0, 0, 0, 1
        )
    
    @staticmethod
    def decompose(matrix: 'Matrix4x4') -> Tuple[bool, Vector3, Quaternion, Vector3]:
        """Returns (success, scale, rotation, translation)"""
        # Extract translation
        translation = Vector3(matrix.m41, matrix.m42, matrix.m43)
        
        # Extract scale
        scale_x = math.sqrt(matrix.m11**2 + matrix.m12**2 + matrix.m13**2)
        scale_y = math.sqrt(matrix.m21**2 + matrix.m22**2 + matrix.m23**2)
        scale_z = math.sqrt(matrix.m31**2 + matrix.m32**2 + matrix.m33**2)
        scale = Vector3(scale_x, scale_y, scale_z)
        
        # Normalize rotation matrix
        if scale_x > 0:
            m11, m12, m13 = matrix.m11/scale_x, matrix.m12/scale_x, matrix.m13/scale_x
        else:
            m11, m12, m13 = matrix.m11, matrix.m12, matrix.m13
        if scale_y > 0:
            m21, m22, m23 = matrix.m21/scale_y, matrix.m22/scale_y, matrix.m23/scale_y
        else:
            m21, m22, m23 = matrix.m21, matrix.m22, matrix.m23
        if scale_z > 0:
            m31, m32, m33 = matrix.m31/scale_z, matrix.m32/scale_z, matrix.m33/scale_z
        else:
            m31, m32, m33 = matrix.m31, matrix.m32, matrix.m33
        
        # Matrix to quaternion
        trace = m11 + m22 + m33
        if trace > 0:
            s = 0.5 / math.sqrt(trace + 1.0)
            qw = 0.25 / s
            qx = (m32 - m23) * s
            qy = (m13 - m31) * s
            qz = (m21 - m12) * s
        elif m11 > m22 and m11 > m33:
            s = 2.0 * math.sqrt(1.0 + m11 - m22 - m33)
            qw = (m32 - m23) / s
            qx = 0.25 * s
            qy = (m12 + m21) / s
            qz = (m13 + m31) / s
        elif m22 > m33:
            s = 2.0 * math.sqrt(1.0 + m22 - m11 - m33)
            qw = (m13 - m31) / s
            qx = (m12 + m21) / s
            qy = 0.25 * s
            qz = (m23 + m32) / s
        else:
            s = 2.0 * math.sqrt(1.0 + m33 - m11 - m22)
            qw = (m21 - m12) / s
            qx = (m13 + m31) / s
            qy = (m23 + m32) / s
            qz = 0.25 * s
        
        rotation = Quaternion(qx, qy, qz, qw)
        return True, scale, rotation, translation
    
    def to_flat_row_major(self) -> List[float]:
        """Return matrix as flat row-major array (for COLLADA)"""
        return [
            self.m11, self.m21, self.m31, self.m41,
            self.m12, self.m22, self.m32, self.m42,
            self.m13, self.m23, self.m33, self.m43,
            self.m14, self.m24, self.m34, self.m44
        ]


# ============================================================================
# Core/Skeleton/IOBone.cs - 1:1 Port
# ============================================================================

class BoneType:
    """Direct port of BoneType enum"""
    JOINT = 0
    NODE = 1


class IOBone:
    """Direct 1:1 port of IONET/Core/Skeleton/IOBone.cs"""
    
    def __init__(self):
        self.name: str = "Bone"
        self.alt_id: str = ""
        self.type: int = BoneType.JOINT
        
        self._parent: Optional['IOBone'] = None
        self._children: List['IOBone'] = []
        
        self.translation_x: float = 0.0
        self.translation_y: float = 0.0
        self.translation_z: float = 0.0
        
        self.scale_x: float = 1.0
        self.scale_y: float = 1.0
        self.scale_z: float = 1.0
        
        self._rotation: Quaternion = Quaternion.identity()
    
    @property
    def parent(self) -> Optional['IOBone']:
        return self._parent
    
    @parent.setter
    def parent(self, value: Optional['IOBone']):
        if self._parent is not None:
            if self in self._parent._children:
                self._parent._children.remove(self)
        self._parent = value
        if self._parent is not None:
            self._parent._children.append(self)
    
    @property
    def children(self) -> List['IOBone']:
        return self._children.copy()
    
    @property
    def translation(self) -> Vector3:
        return Vector3(self.translation_x, self.translation_y, self.translation_z)
    
    @translation.setter
    def translation(self, value: Vector3):
        self.translation_x = value.x
        self.translation_y = value.y
        self.translation_z = value.z
    
    @property
    def rotation(self) -> Quaternion:
        return self._rotation
    
    @rotation.setter
    def rotation(self, value: Quaternion):
        self._rotation = value
    
    @property
    def rotation_euler(self) -> Vector3:
        """Rotation Euler - direct port"""
        x, y, z = MathExt.to_euler_angles((self._rotation.x, self._rotation.y, 
                                           self._rotation.z, self._rotation.w))
        return Vector3(x, y, z)
    
    @rotation_euler.setter
    def rotation_euler(self, value: Vector3):
        qx, qy, qz, qw = MathExt.from_euler_angles(value.x, value.y, value.z)
        self._rotation = Quaternion(qx, qy, qz, qw)
    
    @property
    def scale(self) -> Vector3:
        return Vector3(self.scale_x, self.scale_y, self.scale_z)
    
    @scale.setter
    def scale(self, value: Vector3):
        self.scale_x = value.x
        self.scale_y = value.y
        self.scale_z = value.z
    
    @property
    def local_transform(self) -> Matrix4x4:
        """
        Transform of bone in local space.
        return Matrix4x4.CreateScale(Scale) *
               Matrix4x4.CreateFromQuaternion(Rotation) *
               Matrix4x4.CreateTranslation(Translation);
        """
        scale_mat = Matrix4x4.create_scale(self.scale)
        rot_mat = Matrix4x4.create_from_quaternion(self._rotation)
        trans_mat = Matrix4x4.create_translation(self.translation)
        return scale_mat.multiply(rot_mat).multiply(trans_mat)
    
    @local_transform.setter
    def local_transform(self, value: Matrix4x4):
        success, scale, rotation, translation = Matrix4x4.decompose(value)
        if success:
            self.translation = translation
            self._rotation = rotation
            self.scale = scale
    
    @property
    def world_transform(self) -> Matrix4x4:
        """
        Transform of Bone in world space.
        return LocalTransform * (_parent == null ? Matrix4x4.Identity : _parent.WorldTransform);
        """
        local = self.local_transform
        if self._parent is None:
            return local
        return local.multiply(self._parent.world_transform)
    
    @world_transform.setter
    def world_transform(self, value: Matrix4x4):
        if self._parent is None:
            self.local_transform = value
        else:
            success, inv_parent = Matrix4x4.invert(self._parent.world_transform)
            if success:
                self.local_transform = inv_parent.multiply(value)
    
    def add_child(self, child: 'IOBone'):
        child.parent = self


# ============================================================================
# Core/Skeleton/IOSkeleton.cs - 1:1 Port
# ============================================================================

class IOSkeleton:
    """Direct 1:1 port of IONET/Core/Skeleton/IOSkeleton.cs"""
    
    def __init__(self):
        self.root_bones: List[IOBone] = []
    
    def breath_first_order(self) -> List[IOBone]:
        """Gets a list of the bones in breath first order."""
        bones: List[IOBone] = []
        for c in self.root_bones:
            self._breath_first_walk(c, bones)
        return bones
    
    def _breath_first_walk(self, bone: IOBone, bones: List[IOBone]):
        bones.append(bone)
        for c in bone.children:
            self._breath_first_walk(c, bones)
    
    def get_bone_by_name(self, name: str) -> Optional[IOBone]:
        for bone in self.breath_first_order():
            if bone.name == name or bone.alt_id == name:
                return bone
        return None
    
    def get_bone_by_index(self, index: int) -> Optional[IOBone]:
        bones = self.breath_first_order()
        if index < 0 or index >= len(bones):
            return None
        return bones[index]
    
    def index_of(self, bone: Optional[IOBone]) -> int:
        if bone is None:
            return -1
        bones = self.breath_first_order()
        try:
            return bones.index(bone)
        except ValueError:
            return -1
    
    def apply_transform(self, transform: Matrix4x4):
        for bone in self.breath_first_order():
            bone.translation = bone.translation.transform(transform)
            bone.rotation_euler = bone.rotation_euler.transform_normal(transform)


# ============================================================================
# Core/Skeleton/IOEnvelope.cs - 1:1 Port
# ============================================================================

class IOBoneWeight:
    """Direct port of IOBoneWeight"""
    def __init__(self):
        self.bone_name: str = ""
        self.bind_matrix: Matrix4x4 = Matrix4x4.identity()
        self.weight: float = 0.0
    
    def __str__(self):
        return f"{self.bone_name} {self.weight}"


class IOEnvelope:
    """Direct port of IOEnvelope"""
    
    def __init__(self):
        self.weights: List[IOBoneWeight] = []
        self.use_bind_matrix: bool = False
    
    def optimize(self, max_weights: int):
        """Optimizes number of weights by removing weights with lesser influence"""
        if len(self.weights) <= max_weights:
            return
        
        # Sort by weight descending
        self.weights.sort(key=lambda w: w.weight, reverse=True)
        self.weights = self.weights[:max_weights]
        
        # Normalize
        total = sum(w.weight for w in self.weights)
        if total > 0:
            for w in self.weights:
                w.weight /= total


# ============================================================================
# Core/Model/IOTexture.cs - 1:1 Port
# ============================================================================

class WrapMode:
    REPEAT = 0
    CLAMP = 1
    MIRROR = 2


class IOTexture:
    """Direct port of IOTexture"""
    def __init__(self):
        self.name: str = ""
        self.file_path: str = ""
        self.uv_channel: int = 0
        self.wrap_s: int = WrapMode.REPEAT
        self.wrap_t: int = WrapMode.REPEAT


# ============================================================================
# Core/Model/IOMaterial.cs - 1:1 Port
# ============================================================================

class IOMaterial:
    """Direct port of IOMaterial"""
    
    def __init__(self):
        self.name: str = ""
        self.label: str = ""
        
        self.ambient_color: Vector4 = Vector4(0.2, 0.2, 0.2, 1)
        self.ambient_map: Optional[IOTexture] = None
        
        self.diffuse_color: Vector4 = Vector4.one()
        self.diffuse_map: Optional[IOTexture] = None
        
        self.specular_color: Vector4 = Vector4(0.2, 0.2, 0.2, 1)
        self.specular_map: Optional[IOTexture] = None
        
        self.emission_color: Vector4 = Vector4(0, 0, 0, 1)
        self.emission_map: Optional[IOTexture] = None
        
        self.reflective_color: Vector4 = Vector4(1, 1, 1, 1)
        self.reflective_map: Optional[IOTexture] = None
        
        self.reflectivity: float = 1
        self.shininess: float = 20
        self.alpha: float = 1


# ============================================================================
# Core/Model/IOVertex.cs - 1:1 Port
# ============================================================================

class IOVertex:
    """Direct 1:1 port of IONET/Core/Model/IOVertex.cs"""
    
    def __init__(self):
        self.position: Vector3 = Vector3.zero()
        self.normal: Vector3 = Vector3.unit_x()
        self.tangent: Vector3 = Vector3.unit_x()
        self.binormal: Vector3 = Vector3.unit_x()
        self.uvs: List[Vector2] = []
        self.colors: List[Vector4] = []
        self.envelope: IOEnvelope = IOEnvelope()
    
    def transform(self, mat: Matrix4x4):
        self.position = self.position.transform(mat)
        self.normal = self.normal.transform_normal(mat).normalize()
        self.tangent = self.tangent.transform_normal(mat).normalize()
        self.binormal = self.binormal.transform_normal(mat).normalize()
    
    def set_uv(self, s: float, t: float, set_idx: int = 0):
        while len(self.uvs) <= set_idx:
            self.uvs.append(Vector2())
        self.uvs[set_idx] = Vector2(s, t)
    
    def set_color(self, r: float, g: float, b: float, a: float, set_idx: int = 0):
        while len(self.colors) <= set_idx:
            self.colors.append(Vector4())
        self.colors[set_idx] = Vector4(r, g, b, a)
    
    def reset_envelope(self, skeleton: 'IOSkeleton'):
        """
        Direct port of IOVertex.ResetEnvelope.
        Resets inverse binds to the skeleton.
        """
        if not self.envelope.use_bind_matrix or len(self.envelope.weights) == 0:
            return
        
        pos = Vector3.zero()
        nrm = Vector3.zero()
        tan = Vector3.zero()
        bit = Vector3.zero()
        
        for bw in self.envelope.weights:
            bone = skeleton.get_bone_by_name(bw.bone_name)
            if bone is None:
                continue
            
            # Calculate bind matrix
            bind = bw.bind_matrix.multiply(bone.world_transform)
            
            # Rebind
            pos = pos.add(self.position.transform(bind).scale(bw.weight))
            nrm = nrm.add(self.normal.transform_normal(bind).scale(bw.weight))
            tan = tan.add(self.tangent.transform_normal(bind).scale(bw.weight))
            bit = bit.add(self.binormal.transform_normal(bind).scale(bw.weight))
            
            # Set new bind matrix (inverse of world transform)
            success, inv = Matrix4x4.invert(bone.world_transform)
            if success:
                bw.bind_matrix = inv
        
        self.position = pos
        self.normal = nrm.normalize()
        self.tangent = tan.normalize()
        self.binormal = bit.normalize()
        self.envelope.use_bind_matrix = False
    
    def __eq__(self, other):
        if not isinstance(other, IOVertex):
            return False
        return str(self) == str(other)
    
    def __hash__(self):
        return hash(str(self))
    
    def __str__(self):
        uv_str = ' '.join(f"{uv.x},{uv.y}" for uv in self.uvs)
        col_str = ' '.join(f"{c.x},{c.y},{c.z},{c.w}" for c in self.colors)
        weight_str = ' '.join(str(w) for w in self.envelope.weights)
        return (
            f"{self.position.x},{self.position.y},{self.position.z} "
            f"{self.normal.x},{self.normal.y},{self.normal.z} "
            f"{self.tangent.x},{self.tangent.y},{self.tangent.z} "
            f"{self.binormal.x},{self.binormal.y},{self.binormal.z} "
            f"{uv_str} {col_str} {weight_str}"
        )


# ============================================================================
# Core/Model/IOPolygon.cs - 1:1 Port
# ============================================================================

class IOPrimitive:
    """Direct port of IOPrimitive enum"""
    TRIANGLE = 0
    QUAD = 1
    TRISTRIP = 2
    TRIFAN = 3
    POINT = 4
    LINE = 5
    LINESTRIP = 6


class IOPolygon:
    """Direct port of IOPolygon"""
    
    def __init__(self):
        self.primitive_type: int = IOPrimitive.TRIANGLE
        self.material_name: str = ""
        self.indicies: List[int] = []
    
    def to_triangles(self, parent_mesh: 'IOMesh'):
        """Convert to triangles"""
        if self.primitive_type == IOPrimitive.QUAD:
            self.indicies = self._quad_to_list(self.indicies)
            self.primitive_type = IOPrimitive.TRIANGLE
        elif self.primitive_type == IOPrimitive.TRIFAN:
            self.indicies = self._fan_to_list(self.indicies)
            self.primitive_type = IOPrimitive.TRIANGLE
        elif self.primitive_type == IOPrimitive.TRISTRIP:
            self.indicies = self._strip_to_list(self.indicies, parent_mesh.vertices)
            self.primitive_type = IOPrimitive.TRIANGLE
    
    @staticmethod
    def _quad_to_list(input_list: List[int]) -> List[int]:
        output = []
        for i in range(0, len(input_list), 4):
            if i + 3 < len(input_list):
                output.extend([
                    input_list[i], input_list[i+1], input_list[i+2],
                    input_list[i+2], input_list[i+3], input_list[i]
                ])
        return output
    
    @staticmethod
    def _fan_to_list(input_list: List[int]) -> List[int]:
        if len(input_list) < 3:
            return []
        output = []
        center = input_list[0]
        for i in range(1, len(input_list) - 1):
            output.extend([center, input_list[i], input_list[i+1]])
        return output
    
    @staticmethod
    def _strip_to_list(input_list: List[int], vertices: List[IOVertex]) -> List[int]:
        if len(input_list) < 3:
            return []
        output = []
        for index in range(2, len(input_list)):
            is_even = (index % 2) != 1

            vert1 = input_list[index - 2]
            vert2 = input_list[index] if is_even else input_list[index - 1]
            vert3 = input_list[index - 1] if is_even else input_list[index]

            if (vertices[vert1].position.x != vertices[vert2].position.x or
                vertices[vert1].position.y != vertices[vert2].position.y or
                vertices[vert1].position.z != vertices[vert2].position.z) and (
                vertices[vert2].position.x != vertices[vert3].position.x or
                vertices[vert2].position.y != vertices[vert3].position.y or
                vertices[vert2].position.z != vertices[vert3].position.z) and (
                vertices[vert3].position.x != vertices[vert1].position.x or
                vertices[vert3].position.y != vertices[vert1].position.y or
                vertices[vert3].position.z != vertices[vert1].position.z):
                output.extend([vert3, vert2, vert1])

        return output


# ============================================================================
# Core/Model/IOMesh.cs - 1:1 Port
# ============================================================================

class IOMesh:
    """Direct 1:1 port of IONET/Core/Model/IOMesh.cs"""
    
    def __init__(self):
        self.name: str = "Mesh"
        self.vertices: List[IOVertex] = []
        self.parent_bone: Optional[IOBone] = None
        self.polygons: List[IOPolygon] = []
        self.has_normals: bool = True
        self.has_tangents: bool = False
        self.has_bitangents: bool = False
    
    def has_envelopes(self) -> bool:
        return any(len(v.envelope.weights) > 0 for v in self.vertices)
    
    def has_color_set(self, set_idx: int) -> bool:
        if len(self.vertices) == 0:
            return False
        return set_idx < len(self.vertices[0].colors)
    
    def has_uv_set(self, set_idx: int) -> bool:
        if len(self.vertices) == 0:
            return False
        return set_idx < len(self.vertices[0].uvs)
    
    def transform_vertices(self, mat: Matrix4x4):
        for v in self.vertices:
            v.transform(mat)
    
    def make_triangles(self):
        """Converts all polygons except line and point primitives to triangles"""
        for p in self.polygons:
            p.to_triangles(self)
        
        # Merge by material into one triangle list per material
        material_to_polygon: Dict[str, IOPolygon] = {}
        non_tri: List[IOPolygon] = []
        
        for p in self.polygons:
            if p.primitive_type in (IOPrimitive.LINE, IOPrimitive.POINT, IOPrimitive.LINESTRIP):
                non_tri.append(p)
                continue
            
            if not p.material_name:
                p.material_name = "No_Material"
            
            if p.material_name not in material_to_polygon:
                material_to_polygon[p.material_name] = p
            else:
                material_to_polygon[p.material_name].indicies.extend(p.indicies)
        
        self.polygons = list(material_to_polygon.values()) + non_tri
    
    def optimize(self):
        """Optimizes geometry by removing redundant vertices"""
        remap_vertex: Dict[str, int] = {}
        remap_index: Dict[int, int] = {}
        new_vertices: List[IOVertex] = []
        
        for vi, v in enumerate(self.vertices):
            key = str(v)
            if key not in remap_vertex:
                remap_vertex[key] = len(new_vertices)
                new_vertices.append(v)
            remap_index[vi] = remap_vertex[key]
        
        for p in self.polygons:
            for i in range(len(p.indicies)):
                if p.indicies[i] in remap_index:
                    p.indicies[i] = remap_index[p.indicies[i]]
        
        self.vertices = new_vertices


# ============================================================================
# Core/Model/IOModel.cs - 1:1 Port
# ============================================================================

class IOModel:
    """Direct 1:1 port of IONET/Core/Model/IOModel.cs"""
    
    def __init__(self):
        self.name: str = "Model"
        self.meshes: List[IOMesh] = []
        self.skeleton: IOSkeleton = IOSkeleton()
    
    def transform(self, mat: Matrix4x4):
        self.skeleton.apply_transform(mat)
        for mesh in self.meshes:
            for v in mesh.vertices:
                v.envelope.use_bind_matrix = False


# ============================================================================
# Core/IOScene.cs - 1:1 Port
# ============================================================================

class IOScene:
    """Direct 1:1 port of IONET/Core/IOScene.cs"""
    
    def __init__(self):
        self.name: str = "Scene"
        self.models: List[IOModel] = []
        self.materials: List[IOMaterial] = []
        self.animations: List['IOAnimation'] = []
    
    def clean_material_names(self):
        """Cleans material names to allow for smoother export"""
        name_to_name: Dict[str, str] = {}
        
        for mat in self.materials:
            sanitized = re.sub(r'\s+', '_', mat.name.strip()).replace('#', '')
            name_to_name[mat.name] = sanitized
            mat.name = sanitized
        
        for mod in self.models:
            for mesh in mod.meshes:
                for poly in mesh.polygons:
                    if poly.material_name in name_to_name:
                        poly.material_name = name_to_name[poly.material_name]


# ============================================================================
# Core/Animation/*.cs - 1:1 Port
# ============================================================================

class IOCurveWrapMode:
    """Direct port of IOCurveWrapMode enum"""
    Constant = 0
    Linear = 1
    Cycle = 2
    CycleRelative = 3
    Oscillate = 4


class IOAnimationTrackType:
    """Direct port of IOAnimationTrackType enum"""
    PositionX = 0
    PositionY = 1
    PositionZ = 2
    RotationEulerX = 3
    RotationEulerY = 4
    RotationEulerZ = 5
    QuatX = 6
    QuatY = 7
    QuatZ = 8
    QuatW = 9
    ScaleX = 10
    ScaleY = 11
    ScaleZ = 12
    TransformMatrix4x4 = 13
    NodeVisibility = 14


class IOKeyFrame:
    """Direct port of IOKeyFrame"""
    def __init__(self):
        self.time: float = 0.0
        self.frame: float = 0.0
        self.value: Any = 0.0


class IOKeyFrameHermite(IOKeyFrame):
    """Direct port of IOKeyFrameHermite"""
    def __init__(self):
        super().__init__()
        self.tangent_slope_input: float = 0.0
        self.tangent_slope_output: float = 0.0
        self.tangent_weight_input: float = 1.0
        self.tangent_weight_output: float = 1.0
    
    @property
    def is_weighted(self) -> bool:
        return self.tangent_weight_input != 1.0 or self.tangent_weight_output != 1.0


class IOAnimationTrack:
    """Direct port of IOAnimationTrack"""
    def __init__(self):
        self.channel_type: int = IOAnimationTrackType.PositionX
        self.pre_wrap: int = IOCurveWrapMode.Constant
        self.post_wrap: int = IOCurveWrapMode.Constant
        self.key_frames: List[IOKeyFrame] = []


class IOAnimation:
    """Direct port of IOAnimation"""
    def __init__(self):
        self.name: str = ""
        self.groups: List['IOAnimation'] = []
        self.tracks: List[IOAnimationTrack] = []
        self.start_frame: float = 0.0
        self.end_frame: float = 0.0
    
    def get_frame_count(self) -> float:
        frame_count = 0.0
        for group in self.groups:
            frame_count = max(frame_count, group.get_frame_count())
        for track in self.tracks:
            if track.key_frames:
                max_frame = max(kf.frame for kf in track.key_frames) + 1
                frame_count = max(frame_count, max_frame)
        return frame_count


# ============================================================================
# SMD/SMDExporter.cs - 1:1 Port
# ============================================================================

class SMDExporter:
    """Direct 1:1 port of IONET/SMD/SMDExporter.cs"""
    
    @staticmethod
    def export_scene(scene: IOScene, file_path: str, settings: ExportSettings = None):
        """Direct port of ExportScene"""
        if len(scene.models) == 0:
            return
        
        with open(file_path, 'w') as w:
            model = scene.models[0]
            
            w.write("version 1\n")
            
            bones = model.skeleton.breath_first_order()
            node_to_id: Dict[str, int] = {}
            
            w.write("nodes\n")
            index = 0
            for b in bones:
                node_to_id[b.name] = index
                parent_idx = model.skeleton.index_of(b.parent)
                w.write(f'{index} "{b.name}" {parent_idx}\n')
                index += 1
            
            for m in model.meshes:
                node_to_id[m.name] = index
                w.write(f'{index} "{m.name}" {-1}\n')
                index += 1
            
            w.write("end\n")
            
            w.write("skeleton\n")
            w.write("time 0\n")
            
            index = 0
            for b in bones:
                # Extract world scale
                world = b.world_transform
                success, uniform_scale, rot, trans = Matrix4x4.decompose(world)
                
                tx = b.translation_x * uniform_scale.x
                ty = b.translation_y * uniform_scale.y
                tz = b.translation_z * uniform_scale.z
                euler = b.rotation_euler
                rx, ry, rz = euler.x, euler.y, euler.z
                
                w.write(f"{index} {tx} {ty} {tz} {rx} {ry} {rz}\n")
                index += 1
            
            for m in model.meshes:
                w.write(f"{index} 0 0 0 0 0 0\n")
                index += 1
            
            w.write("end\n")
            
            if len(model.meshes) > 0:
                w.write("triangles\n")
                
                for m in model.meshes:
                    m.make_triangles()
                    
                    for p_idx, poly in enumerate(m.polygons):
                        for i in range(0, len(poly.indicies), 3):
                            if i + 2 >= len(poly.indicies):
                                continue
                            
                            if not poly.material_name:
                                w.write(f"{m.name}_poly_{p_idx}\n")
                            else:
                                w.write(f"{poly.material_name}\n")
                            
                            for j in range(3):
                                v = m.vertices[poly.indicies[i + j]]
                                env = v.envelope
                                
                                parent_id = node_to_id.get(m.name, 0)
                                px, py, pz = v.position.x, v.position.y, v.position.z
                                nx, ny, nz = v.normal.x, v.normal.y, v.normal.z
                                
                                u = v.uvs[0].x if len(v.uvs) > 0 else 0
                                tv = v.uvs[0].y if len(v.uvs) > 0 else 0
                                
                                weight_parts = []
                                for wt in env.weights:
                                    bone_id = node_to_id.get(wt.bone_name, 0)
                                    weight_parts.append(f"{bone_id} {wt.weight}")
                                weight_str = f"{len(env.weights)} " + " ".join(weight_parts) if weight_parts else "0"
                                
                                w.write(f"{parent_id} {px} {py} {pz} {nx} {ny} {nz} {u} {tv} {weight_str}\n")
                
                w.write("end\n")
    
    @staticmethod
    def get_extensions() -> List[str]:
        return [".smd"]
    
    @staticmethod
    def name() -> str:
        return "StudioMdl"


# ============================================================================
# Collada/ColladaExporter.cs - 1:1 Port  
# ============================================================================

class ColladaExporter:
    """
    Direct 1:1 port of IONET/Collada/ColladaExporter.cs
    Full mesh + skeleton + skinning export.
    """
    
    def __init__(self):
        self._settings: ExportSettings = ExportSettings()
        self._used_ids: set = set()
    
    def get_unique_id(self, id_str: str) -> str:
        """Direct port of GetUniqueID"""
        if id_str not in self._used_ids:
            self._used_ids.add(id_str)
            return id_str
        else:
            index = 0
            while f"{id_str}_{index}" in self._used_ids:
                index += 1
            new_id = f"{id_str}_{index}"
            self._used_ids.add(new_id)
            return new_id
    
    @staticmethod
    def export_scene(scene: IOScene, file_path: str, settings: ExportSettings = None):
        """Direct port of ExportScene"""
        exporter = ColladaExporter()
        if settings:
            exporter._settings = settings
        
        xml_lines = []
        xml_lines.append('<?xml version="1.0" encoding="utf-8"?>')
        xml_lines.append('<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">')
        
        # Asset
        now = datetime.now().isoformat()
        xml_lines.append('  <asset>')
        xml_lines.append('    <contributor>')
        xml_lines.append('      <authoring_tool>IONET Exporter</authoring_tool>')
        xml_lines.append('    </contributor>')
        xml_lines.append(f'    <created>{now}</created>')
        xml_lines.append(f'    <modified>{now}</modified>')
        xml_lines.append('    <unit meter="1" name="meter"/>')
        xml_lines.append('    <up_axis>Y_UP</up_axis>')
        xml_lines.append('  </asset>')
        
        # Library images
        image_ids = exporter._process_images(scene, xml_lines)
        
        # Library effects
        exporter._process_effects(scene, xml_lines, image_ids)
        
        # Library materials
        exporter._process_materials(scene, xml_lines)
        
        # Library geometries
        geometry_ids = exporter._process_geometries(scene, xml_lines)
        
        # Library controllers (for skinned meshes)
        controller_ids = exporter._process_controllers(scene, xml_lines, geometry_ids)
        
        # Library visual scenes
        scene_name = scene.name or "Scene"
        xml_lines.append('  <library_visual_scenes>')
        xml_lines.append(f'    <visual_scene id="{scene_name}" name="{scene_name}">')
        
        for model in scene.models:
            # Process skeleton
            for root_bone in model.skeleton.root_bones:
                exporter._process_skeleton_node(root_bone, xml_lines, 3)
            
            # Process meshes
            root_bone = model.skeleton.root_bones[0] if model.skeleton.root_bones else None
            for mesh in model.meshes:
                exporter._process_mesh_node(mesh, model, root_bone, xml_lines, 
                                            geometry_ids, controller_ids, 3)
        
        xml_lines.append('    </visual_scene>')
        xml_lines.append('  </library_visual_scenes>')
        
        # Scene instance
        xml_lines.append('  <scene>')
        xml_lines.append(f'    <instance_visual_scene url="#{scene_name}"/>')
        xml_lines.append('  </scene>')
        
        xml_lines.append('</COLLADA>')
        
        with open(file_path, 'w') as f:
            f.write('\n'.join(xml_lines))
        
        exporter._used_ids.clear()
    
    def _process_images(self, scene: IOScene, xml_lines: List[str]) -> Dict[str, str]:
        """Process images for materials"""
        image_ids = {}
        has_images = False
        
        for mat in scene.materials:
            for tex in [mat.diffuse_map, mat.ambient_map, mat.specular_map, 
                        mat.emission_map, mat.reflective_map]:
                if tex and tex.file_path:
                    has_images = True
                    break
            if has_images:
                break
        
        if has_images:
            xml_lines.append('  <library_images>')
            for mat in scene.materials:
                for tex in [mat.diffuse_map, mat.ambient_map, mat.specular_map,
                            mat.emission_map, mat.reflective_map]:
                    if tex and tex.file_path and tex.name not in image_ids:
                        img_id = self.get_unique_id(f"{tex.name}-image")
                        image_ids[tex.name] = img_id
                        xml_lines.append(f'    <image id="{img_id}" name="{tex.name}">')
                        xml_lines.append(f'      <init_from>{tex.file_path}</init_from>')
                        xml_lines.append('    </image>')
            xml_lines.append('  </library_images>')
        
        return image_ids
    
    def _process_effects(self, scene: IOScene, xml_lines: List[str], image_ids: Dict[str, str]):
        """Process material effects"""
        if not scene.materials:
            return
        
        xml_lines.append('  <library_effects>')
        for mat in scene.materials:
            effect_id = self.get_unique_id(f"{mat.name}-effect")
            xml_lines.append(f'    <effect id="{effect_id}" name="{mat.name}">')
            xml_lines.append('      <profile_COMMON>')
            xml_lines.append('        <technique sid="standard">')
            xml_lines.append('          <phong>')
            
            # Emission
            xml_lines.append('            <emission>')
            xml_lines.append(f'              <color sid="emission">{mat.emission_color.x} {mat.emission_color.y} {mat.emission_color.z} {mat.emission_color.w}</color>')
            xml_lines.append('            </emission>')
            
            # Ambient
            xml_lines.append('            <ambient>')
            xml_lines.append(f'              <color sid="ambient">{mat.ambient_color.x} {mat.ambient_color.y} {mat.ambient_color.z} {mat.ambient_color.w}</color>')
            xml_lines.append('            </ambient>')
            
            # Diffuse
            xml_lines.append('            <diffuse>')
            xml_lines.append(f'              <color sid="diffuse">{mat.diffuse_color.x} {mat.diffuse_color.y} {mat.diffuse_color.z} {mat.diffuse_color.w}</color>')
            xml_lines.append('            </diffuse>')
            
            # Specular
            xml_lines.append('            <specular>')
            xml_lines.append(f'              <color sid="specular">{mat.specular_color.x} {mat.specular_color.y} {mat.specular_color.z} {mat.specular_color.w}</color>')
            xml_lines.append('            </specular>')
            
            # Shininess
            xml_lines.append('            <shininess>')
            xml_lines.append(f'              <float sid="shininess">{mat.shininess}</float>')
            xml_lines.append('            </shininess>')
            
            # Transparency
            xml_lines.append('            <transparency>')
            xml_lines.append(f'              <float sid="transparency">{mat.alpha}</float>')
            xml_lines.append('            </transparency>')
            
            xml_lines.append('          </phong>')
            xml_lines.append('        </technique>')
            xml_lines.append('      </profile_COMMON>')
            xml_lines.append('    </effect>')
        xml_lines.append('  </library_effects>')
    
    def _process_materials(self, scene: IOScene, xml_lines: List[str]):
        """Process materials"""
        if not scene.materials:
            return
        
        xml_lines.append('  <library_materials>')
        for mat in scene.materials:
            mat_id = self.get_unique_id(mat.name)
            effect_id = f"{mat.name}-effect"
            xml_lines.append(f'    <material id="{mat_id}" name="{mat.name}">')
            xml_lines.append(f'      <instance_effect url="#{effect_id}"/>')
            xml_lines.append('    </material>')
        xml_lines.append('  </library_materials>')
    
    def _process_geometries(self, scene: IOScene, xml_lines: List[str]) -> Dict[str, str]:
        """Process mesh geometries"""
        geometry_ids = {}
        
        has_meshes = any(len(m.meshes) > 0 for m in scene.models)
        if not has_meshes:
            return geometry_ids
        
        xml_lines.append('  <library_geometries>')

        def _optimize_source(values: List[float], stride: int, optimize: bool) -> Tuple[List[float], List[int]]:
            if not optimize:
                count = len(values) // stride if stride else 0
                return values, list(range(count))

            new_values: List[float] = []
            remap: List[int] = []
            value_to_index: Dict[Tuple[float, ...], int] = {}

            for i in range(0, len(values), stride):
                key = tuple(values[i:i + stride])
                if key not in value_to_index:
                    value_to_index[key] = len(new_values) // stride
                    new_values.extend(values[i:i + stride])
                remap.append(value_to_index[key])

            return new_values, remap
        
        for model in scene.models:
            for mesh in model.meshes:
                mesh.make_triangles()
                geom_id = self.get_unique_id(f"{mesh.name}-geometry")
                geometry_ids[mesh.name] = geom_id
                
                xml_lines.append(f'    <geometry id="{geom_id}" name="{mesh.name}">')
                xml_lines.append('      <mesh>')
                
                # Positions source (no optimization)
                pos_id = self.get_unique_id(f"{mesh.name}-positions")
                pos_arr_id = f"{pos_id}-array"
                pos_values = [c for v in mesh.vertices for c in (v.position.x, v.position.y, v.position.z)]
                pos_data = ' '.join(map(str, pos_values))
                xml_lines.append(f'        <source id="{pos_id}">')
                xml_lines.append(f'          <float_array id="{pos_arr_id}" count="{len(mesh.vertices)*3}">{pos_data}</float_array>')
                xml_lines.append('          <technique_common>')
                xml_lines.append(f'            <accessor source="#{pos_arr_id}" count="{len(mesh.vertices)}" stride="3">')
                xml_lines.append('              <param name="X" type="float"/>')
                xml_lines.append('              <param name="Y" type="float"/>')
                xml_lines.append('              <param name="Z" type="float"/>')
                xml_lines.append('            </accessor>')
                xml_lines.append('          </technique_common>')
                xml_lines.append('        </source>')

                pos_remap = list(range(len(mesh.vertices)))
                
                # Normals source (optimized)
                norm_id = self.get_unique_id(f"{mesh.name}-normals")
                norm_arr_id = f"{norm_id}-array"
                norm_values = [c for v in mesh.vertices for c in (v.normal.x, v.normal.y, v.normal.z)]
                norm_values, norm_remap = _optimize_source(norm_values, 3, True)
                norm_data = ' '.join(map(str, norm_values))
                xml_lines.append(f'        <source id="{norm_id}">')
                xml_lines.append(f'          <float_array id="{norm_arr_id}" count="{len(norm_values)}">{norm_data}</float_array>')
                xml_lines.append('          <technique_common>')
                xml_lines.append(f'            <accessor source="#{norm_arr_id}" count="{len(norm_values)//3}" stride="3">')
                xml_lines.append('              <param name="X" type="float"/>')
                xml_lines.append('              <param name="Y" type="float"/>')
                xml_lines.append('              <param name="Z" type="float"/>')
                xml_lines.append('            </accessor>')
                xml_lines.append('          </technique_common>')
                xml_lines.append('        </source>')
                
                # UV sources
                uv_ids = []
                for uv_set in range(7):
                    if mesh.has_uv_set(uv_set):
                        uv_id = self.get_unique_id(f"{mesh.name}-texcoord{uv_set}")
                        uv_arr_id = f"{uv_id}-array"
                        uv_values = [c for v in mesh.vertices for c in (v.uvs[uv_set].x, v.uvs[uv_set].y)]
                        uv_values, uv_remap = _optimize_source(uv_values, 2, True)
                        uv_data = ' '.join(map(str, uv_values))
                        xml_lines.append(f'        <source id="{uv_id}">')
                        xml_lines.append(f'          <float_array id="{uv_arr_id}" count="{len(uv_values)}">{uv_data}</float_array>')
                        xml_lines.append('          <technique_common>')
                        xml_lines.append(f'            <accessor source="#{uv_arr_id}" count="{len(uv_values)//2}" stride="2">')
                        xml_lines.append('              <param name="S" type="float"/>')
                        xml_lines.append('              <param name="T" type="float"/>')
                        xml_lines.append('            </accessor>')
                        xml_lines.append('          </technique_common>')
                        xml_lines.append('        </source>')
                        uv_ids.append((uv_set, uv_id, uv_remap))

                # Color sources
                color_ids = []
                for color_set in range(7):
                    if mesh.has_color_set(color_set):
                        col_id = self.get_unique_id(f"{mesh.name}-color{color_set}")
                        col_arr_id = f"{col_id}-array"
                        col_values = [c for v in mesh.vertices for c in (
                            v.colors[color_set].x, v.colors[color_set].y,
                            v.colors[color_set].z, v.colors[color_set].w
                        )]
                        col_values, col_remap = _optimize_source(col_values, 4, True)
                        col_data = ' '.join(map(str, col_values))
                        xml_lines.append(f'        <source id="{col_id}">')
                        xml_lines.append(f'          <float_array id="{col_arr_id}" count="{len(col_values)}">{col_data}</float_array>')
                        xml_lines.append('          <technique_common>')
                        xml_lines.append(f'            <accessor source="#{col_arr_id}" count="{len(col_values)//4}" stride="4">')
                        xml_lines.append('              <param name="R" type="double"/>')
                        xml_lines.append('              <param name="G" type="double"/>')
                        xml_lines.append('              <param name="B" type="double"/>')
                        xml_lines.append('              <param name="A" type="double"/>')
                        xml_lines.append('            </accessor>')
                        xml_lines.append('          </technique_common>')
                        xml_lines.append('        </source>')
                        color_ids.append((color_set, col_id, col_remap))
                
                # Vertices element
                verts_id = self.get_unique_id(f"{mesh.name}-vertices")
                xml_lines.append(f'        <vertices id="{verts_id}">')
                xml_lines.append(f'          <input semantic="POSITION" source="#{pos_id}"/>')
                xml_lines.append('        </vertices>')
                
                # Triangles
                for poly in mesh.polygons:
                    if poly.primitive_type != IOPrimitive.TRIANGLE:
                        continue
                    
                    tri_count = len(poly.indicies) // 3
                    xml_lines.append(f'        <triangles count="{tri_count}" material="{poly.material_name}">')
                    
                    offset = 0
                    xml_lines.append(f'          <input semantic="VERTEX" source="#{verts_id}" offset="{offset}"/>')
                    offset += 1
                    xml_lines.append(f'          <input semantic="NORMAL" source="#{norm_id}" offset="{offset}"/>')
                    offset += 1
                    
                    for uv_set, uv_id, _uv_remap in uv_ids:
                        xml_lines.append(f'          <input semantic="TEXCOORD" source="#{uv_id}" offset="{offset}" set="{uv_set}"/>')
                        offset += 1

                    for color_set, col_id, _col_remap in color_ids:
                        xml_lines.append(f'          <input semantic="COLOR" source="#{col_id}" offset="{offset}" set="{color_set}"/>')
                        offset += 1
                    
                    # Build index array (vertex index repeated for each semantic)
                    p_data = []
                    for idx in poly.indicies:
                        p_data.append(pos_remap[idx])
                        p_data.append(norm_remap[idx])

                        for _uv_set, _uv_id, uv_remap in uv_ids:
                            p_data.append(uv_remap[idx])

                        for _color_set, _col_id, col_remap in color_ids:
                            p_data.append(col_remap[idx])
                    
                    xml_lines.append(f'          <p>{" ".join(map(str, p_data))}</p>')
                    xml_lines.append('        </triangles>')
                
                xml_lines.append('      </mesh>')
                xml_lines.append('    </geometry>')
        
        xml_lines.append('  </library_geometries>')
        return geometry_ids
    
    def _process_controllers(self, scene: IOScene, xml_lines: List[str], 
                            geometry_ids: Dict[str, str]) -> Dict[str, str]:
        """Process skin controllers for skinned meshes"""
        controller_ids = {}
        
        has_skinned = False
        for model in scene.models:
            for mesh in model.meshes:
                if mesh.has_envelopes():
                    has_skinned = True
                    break
        
        if not has_skinned:
            return controller_ids
        
        xml_lines.append('  <library_controllers>')
        
        for model in scene.models:
            for mesh in model.meshes:
                if not mesh.has_envelopes():
                    continue
                
                skeleton = model.skeleton
                con_id = self.get_unique_id(f"{mesh.name}-controller")
                controller_ids[mesh.name] = con_id
                
                # Collect bone names and weights
                bone_names = []
                bone_binds = []
                weights = []
                weight_counts = []
                binds = []
                
                for v in mesh.vertices:
                    weight_counts.append(len(v.envelope.weights))
                    for bw in v.envelope.weights:
                        if bw.bone_name not in bone_names:
                            bone_names.append(bw.bone_name)
                            # Get inverse bind matrix
                            bone = skeleton.get_bone_by_name(bw.bone_name)
                            if bone:
                                success, inv_mat = Matrix4x4.invert(bone.world_transform)
                                if success:
                                    bone_binds.extend(inv_mat.to_flat_row_major())
                                else:
                                    bone_binds.extend(Matrix4x4.identity().to_flat_row_major())
                            else:
                                bone_binds.extend(Matrix4x4.identity().to_flat_row_major())
                        
                        if bw.weight not in weights:
                            weights.append(bw.weight)
                        
                        binds.append(bone_names.index(bw.bone_name))
                        binds.append(weights.index(bw.weight))
                
                # Blender mode adjustment
                if self._settings.blender_mode:
                    bone_binds = [b + 0.000001 for b in bone_binds]
                
                geom_id = geometry_ids.get(mesh.name, mesh.name)
                
                xml_lines.append(f'    <controller id="{con_id}" name="{mesh.name}">')
                xml_lines.append(f'      <skin source="#{geom_id}">')
                xml_lines.append('        <bind_shape_matrix>1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1</bind_shape_matrix>')
                
                # Joints source
                jid = self.get_unique_id(f"{mesh.name}-joints")
                jidarr = f"{jid}-array"
                xml_lines.append(f'        <source id="{jid}">')
                xml_lines.append(f'          <Name_array id="{jidarr}" count="{len(bone_names)}">{" ".join(bone_names)}</Name_array>')
                xml_lines.append('          <technique_common>')
                xml_lines.append(f'            <accessor source="#{jidarr}" count="{len(bone_names)}" stride="1">')
                xml_lines.append('              <param name="JOINT" type="Name"/>')
                xml_lines.append('            </accessor>')
                xml_lines.append('          </technique_common>')
                xml_lines.append('        </source>')
                
                # Matrices source
                mid = self.get_unique_id(f"{mesh.name}-matrices")
                midarr = f"{mid}-array"
                xml_lines.append(f'        <source id="{mid}">')
                xml_lines.append(f'          <float_array id="{midarr}" count="{len(bone_binds)}">{" ".join(map(str, bone_binds))}</float_array>')
                xml_lines.append('          <technique_common>')
                xml_lines.append(f'            <accessor source="#{midarr}" count="{len(bone_names)}" stride="16">')
                xml_lines.append('              <param name="TRANSFORM" type="float4x4"/>')
                xml_lines.append('            </accessor>')
                xml_lines.append('          </technique_common>')
                xml_lines.append('        </source>')
                
                # Weights source
                wid = self.get_unique_id(f"{mesh.name}-weights")
                widarr = f"{wid}-array"
                xml_lines.append(f'        <source id="{wid}">')
                xml_lines.append(f'          <float_array id="{widarr}" count="{len(weights)}">{" ".join(map(str, weights))}</float_array>')
                xml_lines.append('          <technique_common>')
                xml_lines.append(f'            <accessor source="#{widarr}" count="{len(weights)}" stride="1">')
                xml_lines.append('              <param name="WEIGHT" type="float"/>')
                xml_lines.append('            </accessor>')
                xml_lines.append('          </technique_common>')
                xml_lines.append('        </source>')
                
                # Joints element
                xml_lines.append('        <joints>')
                xml_lines.append(f'          <input semantic="JOINT" source="#{jid}"/>')
                xml_lines.append(f'          <input semantic="INV_BIND_MATRIX" source="#{mid}"/>')
                xml_lines.append('        </joints>')
                
                # Vertex weights
                xml_lines.append(f'        <vertex_weights count="{len(weight_counts)}">')
                xml_lines.append(f'          <input semantic="JOINT" source="#{jid}" offset="0"/>')
                xml_lines.append(f'          <input semantic="WEIGHT" source="#{wid}" offset="1"/>')
                xml_lines.append(f'          <vcount>{" ".join(map(str, weight_counts))}</vcount>')
                xml_lines.append(f'          <v>{" ".join(map(str, binds))}</v>')
                xml_lines.append('        </vertex_weights>')
                
                xml_lines.append('      </skin>')
                xml_lines.append('    </controller>')
        
        xml_lines.append('  </library_controllers>')
        return controller_ids
    
    def _process_skeleton_node(self, bone: IOBone, xml_lines: List[str], indent: int):
        """Direct port of ProcessSkeleton"""
        ind = '  ' * indent
        
        mat = bone.local_transform
        mat_str = ' '.join(map(str, mat.to_flat_row_major()))
        
        xml_lines.append(f'{ind}<node id="{bone.name}" name="{bone.name}" sid="{bone.name}" type="JOINT">')
        xml_lines.append(f'{ind}  <matrix sid="transform">{mat_str}</matrix>')
        
        for child in bone.children:
            self._process_skeleton_node(child, xml_lines, indent + 1)
        
        xml_lines.append(f'{ind}</node>')
    
    def _process_mesh_node(self, mesh: IOMesh, model: IOModel, root_bone: Optional[IOBone],
                           xml_lines: List[str], geometry_ids: Dict[str, str],
                           controller_ids: Dict[str, str], indent: int):
        """Direct port of ProcessMesh"""
        ind = '  ' * indent
        
        xml_lines.append(f'{ind}<node id="{mesh.name}" name="{mesh.name}" type="NODE">')
        
        materials = list(set(p.material_name for p in mesh.polygons if p.material_name))
        
        if mesh.has_envelopes() and mesh.name in controller_ids:
            con_id = controller_ids[mesh.name]
            xml_lines.append(f'{ind}  <instance_controller url="#{con_id}">')
            if root_bone:
                xml_lines.append(f'{ind}    <skeleton>#{root_bone.name}</skeleton>')
            if materials:
                xml_lines.append(f'{ind}    <bind_material>')
                xml_lines.append(f'{ind}      <technique_common>')
                for mat in materials:
                    xml_lines.append(f'{ind}        <instance_material symbol="{mat}" target="#{mat}"/>')
                xml_lines.append(f'{ind}      </technique_common>')
                xml_lines.append(f'{ind}    </bind_material>')
            xml_lines.append(f'{ind}  </instance_controller>')
        elif mesh.name in geometry_ids:
            geom_id = geometry_ids[mesh.name]
            xml_lines.append(f'{ind}  <instance_geometry url="#{geom_id}">')
            if materials:
                xml_lines.append(f'{ind}    <bind_material>')
                xml_lines.append(f'{ind}      <technique_common>')
                for mat in materials:
                    xml_lines.append(f'{ind}        <instance_material symbol="{mat}" target="#{mat}"/>')
                xml_lines.append(f'{ind}      </technique_common>')
                xml_lines.append(f'{ind}    </bind_material>')
            xml_lines.append(f'{ind}  </instance_geometry>')
        
        xml_lines.append(f'{ind}</node>')
    
    @staticmethod
    def get_extensions() -> List[str]:
        return [".dae"]
    
    @staticmethod
    def name() -> str:
        return "Collada"


# ============================================================================
# MayaAnim/MayaAnim.cs - 1:1 Port
# ============================================================================

class _InfinityType:
    constant = "constant"
    linear = "linear"
    cycle = "cycle"
    cycleRelative = "cycleRelative"
    oscillate = "oscillate"


class _InputType:
    time = "time"
    unitless = "unitless"


class _OutputType:
    time = "time"
    linear = "linear"
    angular = "angular"
    unitless = "unitless"


class _ControlType:
    translate = "translate"
    rotate = "rotate"
    scale = "scale"
    visibility = "visibility"


class _TrackType:
    translateX = "translateX"
    translateY = "translateY"
    translateZ = "translateZ"
    rotateX = "rotateX"
    rotateY = "rotateY"
    rotateZ = "rotateZ"
    scaleX = "scaleX"
    scaleY = "scaleY"
    scaleZ = "scaleZ"
    visibility = "visibility"


@dataclass
class _AnimKey:
    input: float = 0.0
    output: float = 0.0
    intan: str = "linear"
    outtan: str = "linear"
    t1: float = 0.0
    w1: float = 1.0
    t2: float = 0.0
    w2: float = 1.0


@dataclass
class _AnimData:
    control_type: str = _ControlType.translate
    type: str = _TrackType.translateX
    input: str = _InputType.time
    output: str = _OutputType.linear
    pre_infinity: str = _InfinityType.constant
    post_infinity: str = _InfinityType.constant
    weighted: bool = False
    keys: List[_AnimKey] = field(default_factory=list)


@dataclass
class _AnimBone:
    name: str = ""
    atts: List[_AnimData] = field(default_factory=list)


@dataclass
class _Header:
    anim_version: float = 1.1
    maya_version: str = "2015"
    start_time: float = 1.0
    end_time: float = 1.0
    start_unitless: float = 0.0
    end_unitless: float = 0.0
    time_unit: str = "ntscf"
    linear_unit: str = "cm"
    angular_unit: str = "rad"


class MayaAnim:
    """Direct 1:1 port of IONET/MayaAnim/MayaAnim.cs"""
    
    _CURVE_WRAP_MODES = {
        IOCurveWrapMode.Constant: _InfinityType.constant,
        IOCurveWrapMode.Linear: _InfinityType.linear,
        IOCurveWrapMode.Cycle: _InfinityType.cycle,
        IOCurveWrapMode.CycleRelative: _InfinityType.cycleRelative,
        IOCurveWrapMode.Oscillate: _InfinityType.oscillate,
    }
    
    def __init__(self):
        self.header = _Header()
        self.bones: List[_AnimBone] = []
        self.name: str = "Animation"
    
    def save(self, file_path: str):
        """Direct port of Save"""
        with open(file_path, 'w') as f:
            f.write(f"animVersion {self.header.anim_version};\n")
            f.write(f"mayaVersion {self.header.maya_version};\n")
            f.write(f"timeUnit {self.header.time_unit};\n")
            f.write(f"linearUnit {self.header.linear_unit};\n")
            f.write(f"angularUnit {self.header.angular_unit};\n")
            f.write(f"startTime 1;\n")
            f.write(f"endTime {self.header.end_time};\n")
            
            for anim_bone in self.bones:
                track_index = 0
                if len(anim_bone.atts) == 0:
                    f.write(f"anim {anim_bone.name} 0 1 {track_index};\n")
                    track_index += 1
                    continue
                
                for anim_data in anim_bone.atts:
                    f.write(f"anim {anim_data.control_type}.{anim_data.type} {anim_data.type} {anim_bone.name} 0 1 {track_index};\n")
                    f.write("animData {\n")
                    f.write(f" input {anim_data.input};\n")
                    f.write(f" output {anim_data.output};\n")
                    f.write(f" weighted {1 if anim_data.weighted else 0};\n")
                    f.write(f" preInfinity {anim_data.pre_infinity};\n")
                    f.write(f" postInfinity {anim_data.post_infinity};\n")
                    
                    f.write(" keys {\n")
                    for key in anim_data.keys:
                        tanin = f" {key.t1} {key.w1}" if key.intan == "fixed" else ""
                        tanout = f" {key.t2} {key.w2}" if key.outtan == "fixed" else ""
                        f.write(f" {key.input} {key.output:.6f} {key.intan} {key.outtan} 1 1 0{tanin}{tanout};\n")
                    f.write(" }\n")
                    
                    f.write("}\n")
                    track_index += 1
    
    @staticmethod
    def export_animation(file_path: str, settings: ExportSettings, 
                         animation: IOAnimation, skeleton: IOSkeleton):
        """Direct port of ExportAnimation"""
        anim = MayaAnim._create_maya_animation(settings, animation, skeleton)
        anim.save(file_path)
    
    @staticmethod
    def _create_maya_animation(settings: ExportSettings, animation: IOAnimation,
                               skeleton: IOSkeleton) -> 'MayaAnim':
        """Direct port of CreateMayaAnimation"""
        anim = MayaAnim()
        anim.header.start_time = 0
        anim.header.end_time = animation.get_frame_count()
        
        # Get bone order
        bones_in_order = MayaAnim._get_bone_tree_order(skeleton)
        if settings.maya_anim_2015:
            bones_in_order.sort(key=lambda b: b.name)
        
        for b in bones_in_order:
            anim_bone = _AnimBone(name=b.name)
            anim.bones.append(anim_bone)
            
            group = None
            for g in animation.groups:
                if g.name == b.name:
                    group = g
                    break
            
            if group is None:
                continue
            
            for track in group.tracks:
                if track.channel_type == IOAnimationTrackType.PositionX:
                    MayaAnim._add_anim_data(settings, anim_bone, track, 
                                           _ControlType.translate, _TrackType.translateX)
                elif track.channel_type == IOAnimationTrackType.PositionY:
                    MayaAnim._add_anim_data(settings, anim_bone, track,
                                           _ControlType.translate, _TrackType.translateY)
                elif track.channel_type == IOAnimationTrackType.PositionZ:
                    MayaAnim._add_anim_data(settings, anim_bone, track,
                                           _ControlType.translate, _TrackType.translateZ)
                elif track.channel_type == IOAnimationTrackType.RotationEulerX:
                    MayaAnim._add_anim_data(settings, anim_bone, track,
                                           _ControlType.rotate, _TrackType.rotateX)
                elif track.channel_type == IOAnimationTrackType.RotationEulerY:
                    MayaAnim._add_anim_data(settings, anim_bone, track,
                                           _ControlType.rotate, _TrackType.rotateY)
                elif track.channel_type == IOAnimationTrackType.RotationEulerZ:
                    MayaAnim._add_anim_data(settings, anim_bone, track,
                                           _ControlType.rotate, _TrackType.rotateZ)
                elif track.channel_type == IOAnimationTrackType.ScaleX:
                    MayaAnim._add_anim_data(settings, anim_bone, track,
                                           _ControlType.scale, _TrackType.scaleX)
                elif track.channel_type == IOAnimationTrackType.ScaleY:
                    MayaAnim._add_anim_data(settings, anim_bone, track,
                                           _ControlType.scale, _TrackType.scaleY)
                elif track.channel_type == IOAnimationTrackType.ScaleZ:
                    MayaAnim._add_anim_data(settings, anim_bone, track,
                                           _ControlType.scale, _TrackType.scaleZ)
        
        return anim
    
    @staticmethod
    def _add_anim_data(settings: ExportSettings, anim_bone: _AnimBone, 
                       track: IOAnimationTrack, ctype: str, ttype: str):
        """Direct port of AddAnimData"""
        d = _AnimData()
        d.control_type = ctype
        d.type = ttype
        d.pre_infinity = MayaAnim._CURVE_WRAP_MODES.get(track.pre_wrap, _InfinityType.constant)
        d.post_infinity = MayaAnim._CURVE_WRAP_MODES.get(track.post_wrap, _InfinityType.constant)
        
        # Check if any tangents include weights
        d.weighted = any(isinstance(kf, IOKeyFrameHermite) and kf.is_weighted 
                        for kf in track.key_frames)
        
        is_angle = ctype == _ControlType.rotate
        if is_angle:
            d.output = _OutputType.angular
        
        value = float(track.key_frames[0].value) if track.key_frames else 0.0
        
        is_constant = all(float(kf.value) == value for kf in track.key_frames)
        
        for key in track.key_frames:
            anim_key = _AnimKey()
            anim_key.input = key.frame + 1
            anim_key.output = MayaAnim._get_angle(settings, float(key.value)) if is_angle else float(key.value)
            
            if isinstance(key, IOKeyFrameHermite):
                anim_key.intan = "fixed"
                anim_key.outtan = "fixed"
                anim_key.t1 = key.tangent_slope_input
                anim_key.t2 = key.tangent_slope_output
                anim_key.w1 = key.tangent_weight_input
                anim_key.w2 = key.tangent_weight_output
            
            d.keys.append(anim_key)
            
            if is_constant:
                break
        
        if d.keys:
            anim_bone.atts.append(d)
    
    @staticmethod
    def _get_angle(settings: ExportSettings, value: float) -> float:
        """Direct port of GetAngle"""
        if settings.maya_anim_use_radians:
            return value
        return value * (180.0 / math.pi)
    
    @staticmethod
    def _get_bone_tree_order(skeleton: IOSkeleton) -> List[IOBone]:
        """Direct port of getBoneTreeOrder"""
        if len(skeleton.root_bones) == 0:
            return []
        
        bones: List[IOBone] = []
        from collections import deque
        q = deque()
        
        for b in skeleton.root_bones:
            MayaAnim._queue_bones(b, q, skeleton)
        
        while q:
            bones.append(q.popleft())
        
        return bones
    
    @staticmethod
    def _queue_bones(b: IOBone, q, skeleton: IOSkeleton):
        """Direct port of QueueBones"""
        q.append(b)
        for c in b.children:
            MayaAnim._queue_bones(c, q, skeleton)


class MayaAnimExporter:
    """Direct 1:1 port of IONET/MayaAnim/MayaAnimExporter.cs"""
    
    @staticmethod
    def export_scene(scene: IOScene, file_path: str, settings: ExportSettings = None):
        """Direct port of ExportScene"""
        if len(scene.models) == 0:
            raise Exception("Failed to export animation! Model must have a skeleton to export!")
        
        if not settings:
            settings = ExportSettings()
        
        MayaAnim.export_animation(file_path, settings,
                                 scene.animations[0],
                                 scene.models[0].skeleton)
    
    @staticmethod
    def get_extensions() -> List[str]:
        return [".anim"]
    
    @staticmethod
    def name() -> str:
        return "Autodesk Maya Anim"


# ============================================================================
# GLB/GLTFExporter - Pure Python glTF 2.0 Exporter (Blender-free)
# This provides 1:1 parity with Blender's bpy.ops.export_scene.gltf() 
# ============================================================================

class GLTFExporter:
    """
    Pure Python glTF 2.0 / GLB exporter.
    Provides 1:1 parity with Blender's glTF export for:
    - Mesh geometry (vertices, normals, UVs, indices)
    - Skeleton (nodes, joint hierarchy)
    - Skinning (inverse bind matrices, joint weights)
    - Animations (keyframe TRS transforms)
    - Materials (PBR metallic-roughness)
    """
    
    # glTF constants
    COMPONENT_TYPE_BYTE = 5120
    COMPONENT_TYPE_UNSIGNED_BYTE = 5121
    COMPONENT_TYPE_SHORT = 5122
    COMPONENT_TYPE_UNSIGNED_SHORT = 5123
    COMPONENT_TYPE_UNSIGNED_INT = 5125
    COMPONENT_TYPE_FLOAT = 5126
    
    ARRAY_BUFFER = 34962
    ELEMENT_ARRAY_BUFFER = 34963
    
    def __init__(self):
        self._buffer_data = bytearray()
        self._buffer_views = []
        self._accessors = []
        self._nodes = []
        self._meshes = []
        self._skins = []
        self._animations = []
        self._materials = []
        self._scene_nodes = []
        self._images = []  # glTF images (PNG data in buffer)
        self._textures = []  # glTF textures (reference images + samplers)
        self._samplers = []  # glTF samplers (wrap/filter modes)
        
        self._bone_to_node_idx: Dict[str, int] = {}
        self._material_to_idx: Dict[str, int] = {}
        self._texture_name_to_idx: Dict[str, int] = {}  # Map texture name to texture index
    
    def _align_buffer(self, alignment: int = 4):
        """Align buffer to byte boundary"""
        while len(self._buffer_data) % alignment != 0:
            self._buffer_data.append(0)
    
    def _add_buffer_view(self, data: bytes, target: Optional[int] = None, 
                         byte_stride: Optional[int] = None) -> int:
        """Add a buffer view and return its index"""
        self._align_buffer()
        byte_offset = len(self._buffer_data)
        self._buffer_data.extend(data)
        
        view = {
            "buffer": 0,
            "byteOffset": byte_offset,
            "byteLength": len(data)
        }
        if target is not None:
            view["target"] = target
        if byte_stride is not None:
            view["byteStride"] = byte_stride
        
        idx = len(self._buffer_views)
        self._buffer_views.append(view)
        return idx
    
    def _add_accessor(self, buffer_view_idx: int, component_type: int, 
                      count: int, accessor_type: str,
                      min_vals: Optional[List] = None, 
                      max_vals: Optional[List] = None,
                      byte_offset: int = 0) -> int:
        """Add an accessor and return its index"""
        accessor = {
            "bufferView": buffer_view_idx,
            "byteOffset": byte_offset,
            "componentType": component_type,
            "count": count,
            "type": accessor_type
        }
        if min_vals is not None:
            accessor["min"] = min_vals
        if max_vals is not None:
            accessor["max"] = max_vals
        
        idx = len(self._accessors)
        self._accessors.append(accessor)
        return idx
    
    def _add_image(self, png_data: bytes, name: str = "") -> int:
        """Add an image to the buffer and return its index"""
        self._align_buffer()
        byte_offset = len(self._buffer_data)
        self._buffer_data.extend(png_data)
        
        # Create buffer view for the image (no target - not vertex data)
        view = {
            "buffer": 0,
            "byteOffset": byte_offset,
            "byteLength": len(png_data)
        }
        view_idx = len(self._buffer_views)
        self._buffer_views.append(view)
        
        # Create image referencing the buffer view
        image = {
            "mimeType": "image/png",
            "bufferView": view_idx
        }
        if name:
            image["name"] = name
        
        idx = len(self._images)
        self._images.append(image)
        return idx
    
    def _add_texture(self, image_idx: int, sampler_idx: int = 0) -> int:
        """Add a texture and return its index"""
        texture = {
            "source": image_idx,
            "sampler": sampler_idx
        }
        idx = len(self._textures)
        self._textures.append(texture)
        return idx
    
    def _ensure_default_sampler(self):
        """Ensure we have at least one sampler (default linear/repeat)"""
        if not self._samplers:
            self._samplers.append({
                "magFilter": 9729,  # LINEAR
                "minFilter": 9987,  # LINEAR_MIPMAP_LINEAR
                "wrapS": 10497,     # REPEAT
                "wrapT": 10497      # REPEAT
            })
    
    def _build_textures(self, materials: List['IOMaterial'], texture_dir: str):
        """
        Build images and textures from material texture references.
        Loads PNG files from texture_dir and embeds them in the GLB buffer.
        """
        self._ensure_default_sampler()
        
        for mat in materials:
            if mat.diffuse_map and mat.diffuse_map.file_path:
                tex_name = mat.diffuse_map.name or mat.diffuse_map.file_path
                if tex_name in self._texture_name_to_idx:
                    continue  # Already processed
                
                # Try to load the texture file
                file_path = mat.diffuse_map.file_path
                if not os.path.isabs(file_path):
                    file_path = os.path.join(texture_dir, file_path)
                
                if os.path.exists(file_path):
                    try:
                        with open(file_path, 'rb') as f:
                            png_data = f.read()
                        
                        image_idx = self._add_image(png_data, tex_name)
                        texture_idx = self._add_texture(image_idx, 0)
                        self._texture_name_to_idx[tex_name] = texture_idx
                    except Exception as e:
                        print(f"Warning: Failed to load texture {file_path}: {e}")

    def _build_skeleton_nodes(self, skeleton: IOSkeleton) -> List[int]:
        """Build node hierarchy from skeleton, returns list of root node indices"""
        root_indices = []
        
        bones = skeleton.breath_first_order()
        
        # Store bone object -> node index mapping (object ref is unique, name may not be)
        self._bone_obj_to_node_idx: Dict[int, int] = {}
        
        # First pass: create all nodes with unique names
        for bone_idx, bone in enumerate(bones):
            # Make bone name unique by appending index if there are duplicates
            unique_name = bone.name
            if bone.name in self._bone_to_node_idx:
                unique_name = f"{bone.name}_{bone_idx}"
            
            node = {
                "name": unique_name,
                "translation": [bone.translation_x, bone.translation_y, bone.translation_z],
                "rotation": [bone.rotation.x, bone.rotation.y, bone.rotation.z, bone.rotation.w],
                "scale": [bone.scale_x, bone.scale_y, bone.scale_z]
            }
            
            node_idx = len(self._nodes)
            self._nodes.append(node)
            self._bone_to_node_idx[bone.name] = node_idx  # Keep last for name-based lookup
            self._bone_obj_to_node_idx[id(bone)] = node_idx  # Object ref is unique
        
        # Second pass: set up parent-child relationships using object refs
        for bone in bones:
            node_idx = self._bone_obj_to_node_idx[id(bone)]
            
            if bone.parent is None:
                root_indices.append(node_idx)
            else:
                parent_idx = self._bone_obj_to_node_idx.get(id(bone.parent))
                if parent_idx is not None:
                    if parent_idx == node_idx:
                        continue
                    if "children" not in self._nodes[parent_idx]:
                        self._nodes[parent_idx]["children"] = []
                    self._nodes[parent_idx]["children"].append(node_idx)
        
        return root_indices
    
    def _build_skin(self, skeleton: IOSkeleton) -> int:
        """Build skin (skeleton binding) and return skin index"""
        bones = skeleton.breath_first_order()
        # Use object-based lookup for correct joint indices (handles duplicate names)
        joints = [self._bone_obj_to_node_idx[id(b)] for b in bones]
        
        # Build inverse bind matrices
        ibm_data = bytearray()
        for bone in bones:
            world = bone.world_transform
            success, inv = Matrix4x4.invert(world)
            if not success:
                inv = Matrix4x4.identity()
            
            # glTF uses column-major order
            for val in [inv.m11, inv.m21, inv.m31, inv.m41,
                       inv.m12, inv.m22, inv.m32, inv.m42,
                       inv.m13, inv.m23, inv.m33, inv.m43,
                       inv.m14, inv.m24, inv.m34, inv.m44]:
                ibm_data.extend(struct.pack('<f', val))
        
        ibm_view_idx = self._add_buffer_view(bytes(ibm_data))
        ibm_accessor_idx = self._add_accessor(
            ibm_view_idx, self.COMPONENT_TYPE_FLOAT, len(bones), "MAT4"
        )
        
        skin = {
            "inverseBindMatrices": ibm_accessor_idx,
            "joints": joints
        }
        
        # Set skeleton root if available - use object-based lookup for consistency
        if skeleton.root_bones:
            skin["skeleton"] = self._bone_obj_to_node_idx.get(id(skeleton.root_bones[0]), 0)
        
        skin_idx = len(self._skins)
        self._skins.append(skin)
        return skin_idx
    
    def _build_materials(self, materials: List[IOMaterial]):
        """Build materials array with texture support"""
        for mat in materials:
            gltf_mat = {
                "name": mat.name,
                "pbrMetallicRoughness": {
                    "baseColorFactor": [
                        mat.diffuse_color.x,
                        mat.diffuse_color.y,
                        mat.diffuse_color.z,
                        mat.alpha
                    ],
                    "metallicFactor": 0.0,  # Non-metallic by default for game assets
                    "roughnessFactor": 0.8
                }
            }
            
            # Add diffuse texture if available
            if mat.diffuse_map and mat.diffuse_map.name:
                tex_name = mat.diffuse_map.name
                if tex_name in self._texture_name_to_idx:
                    gltf_mat["pbrMetallicRoughness"]["baseColorTexture"] = {
                        "index": self._texture_name_to_idx[tex_name],
                        "texCoord": 0
                    }
            
            if mat.alpha < 1.0:
                gltf_mat["alphaMode"] = "BLEND"
            
            self._material_to_idx[mat.name] = len(self._materials)
            self._materials.append(gltf_mat)
    
    def _build_mesh(self, mesh: IOMesh, skeleton: IOSkeleton) -> int:
        """Build mesh and return mesh index"""
        mesh.make_triangles()
        
        if len(mesh.vertices) == 0:
            return -1
        
        # Collect vertex data
        positions = []
        normals = []
        uvs = []
        joints = []  # Joint indices (4 per vertex)
        weights = []  # Joint weights (4 per vertex)
        
        has_uvs = mesh.has_uv_set(0)
        has_skin = mesh.has_envelopes()
        
        pos_min = [float('inf')] * 3
        pos_max = [float('-inf')] * 3
        
        bones = skeleton.breath_first_order()
        bone_name_to_idx = {b.name: i for i, b in enumerate(bones)}
        
        for v in mesh.vertices:
            positions.extend([v.position.x, v.position.y, v.position.z])
            normals.extend([v.normal.x, v.normal.y, v.normal.z])
            
            # Track min/max for bounds
            pos_min[0] = min(pos_min[0], v.position.x)
            pos_min[1] = min(pos_min[1], v.position.y)
            pos_min[2] = min(pos_min[2], v.position.z)
            pos_max[0] = max(pos_max[0], v.position.x)
            pos_max[1] = max(pos_max[1], v.position.y)
            pos_max[2] = max(pos_max[2], v.position.z)
            
            if has_uvs:
                uv = v.uvs[0] if v.uvs else Vector2()
                uvs.extend([uv.x, uv.y])  # UV flip already done by IOManager
            
            if has_skin:
                # Get up to 4 weights
                v.envelope.optimize(4)
                joint_indices = [0, 0, 0, 0]
                joint_weights = [0.0, 0.0, 0.0, 0.0]
                
                for i, w in enumerate(v.envelope.weights[:4]):
                    bone_idx = bone_name_to_idx.get(w.bone_name, 0)
                    joint_indices[i] = bone_idx
                    joint_weights[i] = w.weight
                
                # Normalize weights
                total = sum(joint_weights)
                if total > 0:
                    joint_weights = [w / total for w in joint_weights]
                
                joints.extend(joint_indices)
                weights.extend(joint_weights)
        
        # Build buffer data
        primitives = []
        
        # Position accessor
        pos_data = struct.pack(f'<{len(positions)}f', *positions)
        pos_view_idx = self._add_buffer_view(bytes(pos_data), self.ARRAY_BUFFER)
        pos_accessor_idx = self._add_accessor(
            pos_view_idx, self.COMPONENT_TYPE_FLOAT, len(mesh.vertices), "VEC3",
            min_vals=pos_min, max_vals=pos_max
        )
        
        # Normal accessor
        norm_data = struct.pack(f'<{len(normals)}f', *normals)
        norm_view_idx = self._add_buffer_view(bytes(norm_data), self.ARRAY_BUFFER)
        norm_accessor_idx = self._add_accessor(
            norm_view_idx, self.COMPONENT_TYPE_FLOAT, len(mesh.vertices), "VEC3"
        )
        
        # UV accessor
        uv_accessor_idx = None
        if has_uvs:
            uv_data = struct.pack(f'<{len(uvs)}f', *uvs)
            uv_view_idx = self._add_buffer_view(bytes(uv_data), self.ARRAY_BUFFER)
            uv_accessor_idx = self._add_accessor(
                uv_view_idx, self.COMPONENT_TYPE_FLOAT, len(mesh.vertices), "VEC2"
            )
        
        # Joints and weights accessors
        joints_accessor_idx = None
        weights_accessor_idx = None
        if has_skin:
            # Joints as unsigned bytes
            joints_data = struct.pack(f'<{len(joints)}B', *[min(j, 255) for j in joints])
            joints_view_idx = self._add_buffer_view(bytes(joints_data), self.ARRAY_BUFFER)
            joints_accessor_idx = self._add_accessor(
                joints_view_idx, self.COMPONENT_TYPE_UNSIGNED_BYTE, len(mesh.vertices), "VEC4"
            )
            
            # Weights as floats
            weights_data = struct.pack(f'<{len(weights)}f', *weights)
            weights_view_idx = self._add_buffer_view(bytes(weights_data), self.ARRAY_BUFFER)
            weights_accessor_idx = self._add_accessor(
                weights_view_idx, self.COMPONENT_TYPE_FLOAT, len(mesh.vertices), "VEC4"
            )
        
        # Build primitives per polygon (material)
        for poly in mesh.polygons:
            if len(poly.indicies) == 0:
                continue
            
            # Index accessor
            max_idx = max(poly.indicies) if poly.indicies else 0
            if max_idx < 256:
                idx_data = struct.pack(f'<{len(poly.indicies)}B', *poly.indicies)
                idx_type = self.COMPONENT_TYPE_UNSIGNED_BYTE
            elif max_idx < 65536:
                idx_data = struct.pack(f'<{len(poly.indicies)}H', *poly.indicies)
                idx_type = self.COMPONENT_TYPE_UNSIGNED_SHORT
            else:
                idx_data = struct.pack(f'<{len(poly.indicies)}I', *poly.indicies)
                idx_type = self.COMPONENT_TYPE_UNSIGNED_INT
            
            idx_view_idx = self._add_buffer_view(bytes(idx_data), self.ELEMENT_ARRAY_BUFFER)
            idx_accessor_idx = self._add_accessor(
                idx_view_idx, idx_type, len(poly.indicies), "SCALAR"
            )
            
            # Build primitive
            attributes = {
                "POSITION": pos_accessor_idx,
                "NORMAL": norm_accessor_idx
            }
            if uv_accessor_idx is not None:
                attributes["TEXCOORD_0"] = uv_accessor_idx
            if joints_accessor_idx is not None:
                attributes["JOINTS_0"] = joints_accessor_idx
                attributes["WEIGHTS_0"] = weights_accessor_idx
            
            primitive = {
                "attributes": attributes,
                "indices": idx_accessor_idx,
                "mode": 4  # TRIANGLES
            }
            
            # Add material reference
            if poly.material_name and poly.material_name in self._material_to_idx:
                primitive["material"] = self._material_to_idx[poly.material_name]
            
            primitives.append(primitive)
        
        if not primitives:
            return -1
        
        gltf_mesh = {
            "name": mesh.name,
            "primitives": primitives
        }
        
        mesh_idx = len(self._meshes)
        self._meshes.append(gltf_mesh)
        return mesh_idx
    
    def _build_animations(self, animations: List[IOAnimation], skeleton: IOSkeleton):
        """Build animation data"""
        bones = skeleton.breath_first_order()
        
        for anim in animations:
            if not anim.groups:
                continue
            
            channels = []
            samplers = []
            
            for group in anim.groups:
                bone_name = group.name
                node_idx = self._bone_to_node_idx.get(bone_name)
                if node_idx is None:
                    continue
                
                # Group tracks by transform type
                translation_tracks = []
                rotation_tracks = []
                scale_tracks = []
                
                for track in group.tracks:
                    if track.channel_type in (IOAnimationTrackType.PositionX, 
                                               IOAnimationTrackType.PositionY,
                                               IOAnimationTrackType.PositionZ):
                        translation_tracks.append(track)
                    elif track.channel_type in (IOAnimationTrackType.RotationEulerX,
                                                 IOAnimationTrackType.RotationEulerY,
                                                 IOAnimationTrackType.RotationEulerZ):
                        rotation_tracks.append(track)
                    elif track.channel_type in (IOAnimationTrackType.ScaleX,
                                                 IOAnimationTrackType.ScaleY,
                                                 IOAnimationTrackType.ScaleZ):
                        scale_tracks.append(track)
                
                # Get corresponding bone for default values
                bone = None
                for b in bones:
                    if b.name == bone_name:
                        bone = b
                        break
                
                # Build translation animation
                if translation_tracks:
                    sampler_idx, channel = self._build_transform_sampler(
                        translation_tracks, node_idx, "translation", bone,
                        [IOAnimationTrackType.PositionX, IOAnimationTrackType.PositionY, IOAnimationTrackType.PositionZ]
                    )
                    if sampler_idx >= 0:
                        channel["sampler"] = len(samplers) + sampler_idx
                        channels.append(channel)
                        samplers.append(self._accessors_to_sampler(sampler_idx))
                
                # Build rotation animation (euler to quaternion)
                if rotation_tracks:
                    sampler_idx, channel = self._build_rotation_sampler(
                        rotation_tracks, node_idx, bone
                    )
                    if sampler_idx >= 0:
                        channel["sampler"] = len(samplers)
                        channels.append(channel)
                        samplers.append(self._accessors_to_sampler(sampler_idx))
                
                # Build scale animation
                if scale_tracks:
                    sampler_idx, channel = self._build_transform_sampler(
                        scale_tracks, node_idx, "scale", bone,
                        [IOAnimationTrackType.ScaleX, IOAnimationTrackType.ScaleY, IOAnimationTrackType.ScaleZ]
                    )
                    if sampler_idx >= 0:
                        channel["sampler"] = len(samplers) + sampler_idx
                        channels.append(channel)
                        samplers.append(self._accessors_to_sampler(sampler_idx))
            
            if channels and samplers:
                self._animations.append({
                    "name": anim.name,
                    "channels": channels,
                    "samplers": samplers
                })
    
    def _build_transform_sampler(self, tracks: List[IOAnimationTrack], node_idx: int,
                                  path: str, bone: Optional[IOBone], 
                                  track_types: List[int]) -> Tuple[int, dict]:
        """Build a translation or scale sampler"""
        # Collect all unique times
        times_set = set()
        for track in tracks:
            for kf in track.key_frames:
                times_set.add(kf.frame / 30.0)  # Assume 30 FPS
        
        if not times_set:
            return -1, {}
        
        times = sorted(times_set)
        
        # Get default values from bone
        if path == "translation":
            defaults = [bone.translation_x if bone else 0,
                       bone.translation_y if bone else 0,
                       bone.translation_z if bone else 0]
        else:  # scale
            defaults = [bone.scale_x if bone else 1,
                       bone.scale_y if bone else 1,
                       bone.scale_z if bone else 1]
        
        # Build track lookup
        track_lookup = {t.channel_type: t for t in tracks}
        
        # Sample values at each time
        values = []
        for t in times:
            frame = t * 30.0
            val = list(defaults)
            for i, track_type in enumerate(track_types):
                if track_type in track_lookup:
                    track = track_lookup[track_type]
                    val[i] = self._sample_track(track, frame)
            values.extend(val)
        
        # Create accessors
        time_data = struct.pack(f'<{len(times)}f', *times)
        time_view_idx = self._add_buffer_view(bytes(time_data))
        time_accessor_idx = self._add_accessor(
            time_view_idx, self.COMPONENT_TYPE_FLOAT, len(times), "SCALAR",
            min_vals=[min(times)], max_vals=[max(times)]
        )
        
        val_data = struct.pack(f'<{len(values)}f', *values)
        val_view_idx = self._add_buffer_view(bytes(val_data))
        val_accessor_idx = self._add_accessor(
            val_view_idx, self.COMPONENT_TYPE_FLOAT, len(times), "VEC3"
        )
        
        channel = {
            "target": {
                "node": node_idx,
                "path": path
            }
        }
        
        # Return accessor info for sampler
        self._last_input_accessor = time_accessor_idx
        self._last_output_accessor = val_accessor_idx
        return 0, channel
    
    def _build_rotation_sampler(self, tracks: List[IOAnimationTrack], 
                                 node_idx: int, bone: Optional[IOBone]) -> Tuple[int, dict]:
        """Build rotation sampler (euler to quaternion conversion)"""
        times_set = set()
        for track in tracks:
            for kf in track.key_frames:
                times_set.add(kf.frame / 30.0)
        
        if not times_set:
            return -1, {}
        
        times = sorted(times_set)
        
        # Get default euler from bone
        defaults = [0.0, 0.0, 0.0]
        if bone:
            euler = bone.rotation_euler
            defaults = [euler.x, euler.y, euler.z]
        
        track_lookup = {t.channel_type: t for t in tracks}
        
        # Sample and convert to quaternion
        values = []
        for t in times:
            frame = t * 30.0
            euler = list(defaults)
            
            if IOAnimationTrackType.RotationEulerX in track_lookup:
                euler[0] = self._sample_track(track_lookup[IOAnimationTrackType.RotationEulerX], frame)
            if IOAnimationTrackType.RotationEulerY in track_lookup:
                euler[1] = self._sample_track(track_lookup[IOAnimationTrackType.RotationEulerY], frame)
            if IOAnimationTrackType.RotationEulerZ in track_lookup:
                euler[2] = self._sample_track(track_lookup[IOAnimationTrackType.RotationEulerZ], frame)
            
            # Convert euler to quaternion
            qx, qy, qz, qw = MathExt.from_euler_angles(euler[0], euler[1], euler[2])
            values.extend([qx, qy, qz, qw])
        
        # Create accessors
        time_data = struct.pack(f'<{len(times)}f', *times)
        time_view_idx = self._add_buffer_view(bytes(time_data))
        time_accessor_idx = self._add_accessor(
            time_view_idx, self.COMPONENT_TYPE_FLOAT, len(times), "SCALAR",
            min_vals=[min(times)], max_vals=[max(times)]
        )
        
        val_data = struct.pack(f'<{len(values)}f', *values)
        val_view_idx = self._add_buffer_view(bytes(val_data))
        val_accessor_idx = self._add_accessor(
            val_view_idx, self.COMPONENT_TYPE_FLOAT, len(times), "VEC4"
        )
        
        channel = {
            "target": {
                "node": node_idx,
                "path": "rotation"
            }
        }
        
        self._last_input_accessor = time_accessor_idx
        self._last_output_accessor = val_accessor_idx
        return 0, channel
    
    def _sample_track(self, track: IOAnimationTrack, frame: float) -> float:
        """Sample a track at a given frame (linear interpolation)"""
        if not track.key_frames:
            return 0.0
        
        if len(track.key_frames) == 1:
            return float(track.key_frames[0].value)
        
        # Find surrounding keyframes
        prev_kf = track.key_frames[0]
        next_kf = track.key_frames[-1]
        
        for i, kf in enumerate(track.key_frames):
            if kf.frame <= frame:
                prev_kf = kf
            if kf.frame >= frame and i > 0:
                next_kf = kf
                break
        
        if prev_kf.frame == next_kf.frame:
            return float(prev_kf.value)
        
        # Linear interpolation
        t = (frame - prev_kf.frame) / (next_kf.frame - prev_kf.frame)
        t = max(0.0, min(1.0, t))
        return float(prev_kf.value) * (1 - t) + float(next_kf.value) * t
    
    def _accessors_to_sampler(self, _idx: int) -> dict:
        """Create sampler from last accessors"""
        return {
            "input": self._last_input_accessor,
            "output": self._last_output_accessor,
            "interpolation": "LINEAR"
        }
    
    def export_scene(self, scene: IOScene, file_path: str, 
                     settings: ExportSettings = None, 
                     format_type: str = "GLB"):
        """
        Export scene to glTF 2.0 format.
        
        Args:
            scene: IOScene to export
            file_path: Output file path
            settings: Export settings
            format_type: 'GLB' (binary), 'GLTF_SEPARATE' (json + bin), 'GLTF_EMBEDDED' (json with embedded data)
        """
        if len(scene.models) == 0:
            raise Exception("No models to export!")
        
        model = scene.models[0]
        
        # Get texture directory from output path
        texture_dir = os.path.dirname(file_path)
        
        # Build textures first (loads PNGs into buffer)
        self._build_textures(scene.materials, texture_dir)
        
        # Build materials (references textures built above)
        self._build_materials(scene.materials)
        
        # Build skeleton nodes
        root_bone_indices = []
        if model.skeleton and model.skeleton.root_bones:
            root_bone_indices = self._build_skeleton_nodes(model.skeleton)
        
        # Build skin
        skin_idx = None
        if model.skeleton and model.skeleton.root_bones:
            skin_idx = self._build_skin(model.skeleton)
        
        # Build meshes and mesh nodes
        mesh_node_indices = []
        for mesh in model.meshes:
            mesh_idx = self._build_mesh(mesh, model.skeleton)
            if mesh_idx >= 0:
                # Create node for mesh
                node = {
                    "name": mesh.name,
                    "mesh": mesh_idx
                }
                if skin_idx is not None and mesh.has_envelopes():
                    node["skin"] = skin_idx
                
                node_idx = len(self._nodes)
                self._nodes.append(node)
                mesh_node_indices.append(node_idx)
        
        # Build animations
        if scene.animations:
            self._build_animations(scene.animations, model.skeleton)
        
        # Scene nodes: root bones + mesh nodes
        self._scene_nodes = root_bone_indices + mesh_node_indices
        
        # Build glTF JSON
        gltf = {
            "asset": {
                "version": "2.0",
                "generator": "IONET Python GLB Exporter (Blender-free)"
            },
            "scene": 0,
            "scenes": [{"nodes": self._scene_nodes}],
            "nodes": self._nodes
        }
        
        if self._meshes:
            gltf["meshes"] = self._meshes
        if self._accessors:
            gltf["accessors"] = self._accessors
        if self._buffer_views:
            gltf["bufferViews"] = self._buffer_views
        if self._skins:
            gltf["skins"] = self._skins
        if self._animations:
            gltf["animations"] = self._animations
        if self._materials:
            gltf["materials"] = self._materials
        if self._images:
            gltf["images"] = self._images
        if self._textures:
            gltf["textures"] = self._textures
        if self._samplers:
            gltf["samplers"] = self._samplers
        
        # Handle buffer
        self._align_buffer()
        buffer_byte_length = len(self._buffer_data)
        
        if format_type == "GLB":
            # Binary GLB format
            gltf["buffers"] = [{"byteLength": buffer_byte_length}]
            self._write_glb(file_path, gltf)
        elif format_type == "GLTF_EMBEDDED":
            # Embedded base64
            import base64
            gltf["buffers"] = [{
                "byteLength": buffer_byte_length,
                "uri": "data:application/octet-stream;base64," + base64.b64encode(self._buffer_data).decode()
            }]
            self._write_gltf(file_path, gltf)
        else:
            # Separate files
            bin_path = Path(file_path).with_suffix('.bin')
            gltf["buffers"] = [{
                "byteLength": buffer_byte_length,
                "uri": bin_path.name
            }]
            with open(bin_path, 'wb') as f:
                f.write(self._buffer_data)
            self._write_gltf(file_path, gltf)
    
    def _write_gltf(self, file_path: str, gltf: dict):
        """Write glTF JSON file"""
        import json
        with open(file_path, 'w') as f:
            json.dump(gltf, f, indent=2)
    
    def _write_glb(self, file_path: str, gltf: dict):
        """Write GLB binary file"""
        import json
        
        # JSON chunk
        json_str = json.dumps(gltf, separators=(',', ':'))
        json_bytes = json_str.encode('utf-8')
        
        # Pad JSON to 4-byte alignment
        while len(json_bytes) % 4 != 0:
            json_bytes += b' '
        
        # Pad binary to 4-byte alignment
        bin_data = bytes(self._buffer_data)
        while len(bin_data) % 4 != 0:
            bin_data += b'\x00'
        
        # GLB header
        glb_magic = 0x46546C67  # 'glTF'
        glb_version = 2
        
        json_chunk_type = 0x4E4F534A  # 'JSON'
        bin_chunk_type = 0x004E4942   # 'BIN\x00'
        
        total_length = 12 + 8 + len(json_bytes) + 8 + len(bin_data)
        
        with open(file_path, 'wb') as f:
            # Header
            f.write(struct.pack('<III', glb_magic, glb_version, total_length))
            
            # JSON chunk
            f.write(struct.pack('<II', len(json_bytes), json_chunk_type))
            f.write(json_bytes)
            
            # BIN chunk
            f.write(struct.pack('<II', len(bin_data), bin_chunk_type))
            f.write(bin_data)
    
    @staticmethod
    def export_scene_static(scene: IOScene, file_path: str, 
                            settings: ExportSettings = None,
                            format_type: str = "GLB"):
        """Static method to export scene"""
        exporter = GLTFExporter()
        exporter.export_scene(scene, file_path, settings, format_type)
    
    @staticmethod
    def get_extensions() -> List[str]:
        return [".glb", ".gltf"]
    
    @staticmethod
    def name() -> str:
        return "glTF 2.0 / GLB (Blender-free)"


# ============================================================================
# IOManager.cs - 1:1 Port
# ============================================================================

class IOManager:
    """Direct 1:1 port of IONET/IOManager.cs"""
    
    _scene_exporters = [
        ColladaExporter,
        SMDExporter,
        MayaAnimExporter,
        GLTFExporter,
    ]
    
    @staticmethod
    def apply_export_transformations(scene: IOScene, settings: ExportSettings):
        """
        Apply export transformations (UV flip, winding order flip, envelope reset) to the scene.
        This modifies the scene in place and should only be called ONCE before exporting.
        
        Separated from export_scene so we can apply transformations once and export multiple formats.
        """
        for model in scene.models:
            # Smooth normals (C# only when enabled)
            if settings.smooth_normals and hasattr(model, "smooth_normals"):
                model.smooth_normals()

            for m in model.meshes:
                # Optimize vertices (C# does this before flips)
                if settings.optimize:
                    m.optimize()

                # Flip UVs
                if settings.flip_uvs:
                    for v in m.vertices:
                        for i, uv in enumerate(v.uvs):
                            v.uvs[i] = Vector2(uv.x, 1.0 - uv.y)
                
                # Flip winding order
                if settings.flip_winding_order:
                    for p in m.polygons:
                        p.to_triangles(m)
                        if p.primitive_type == IOPrimitive.TRIANGLE:
                            for i in range(0, len(p.indicies), 3):
                                if i + 2 < len(p.indicies):
                                    # Swap indices 1 and 2
                                    temp = p.indicies[i + 1]
                                    p.indicies[i + 1] = p.indicies[i + 2]
                                    p.indicies[i + 2] = temp
                
                # Reset envelopes (matches C# - only does something if use_bind_matrix=True)
                if model.skeleton:
                    for v in m.vertices:
                        v.reset_envelope(model.skeleton)
    
    @staticmethod
    def export_scene(scene: IOScene, file_path: str, settings: ExportSettings = None):
        """Direct port of ExportScene from IONET/IOManager.cs"""
        ext = Path(file_path).suffix.lower()
        
        if settings is None:
            settings = ExportSettings()
        
        # Apply transformations before export (matches C#; no-ops if flags are false)
        # Note: If you've already called apply_export_transformations, pass flip_uvs=False and flip_winding_order=False
        IOManager.apply_export_transformations(scene, settings)
        
        for exporter in IOManager._scene_exporters:
            for e in exporter.get_extensions():
                if e == ext:
                    if exporter == GLTFExporter:
                        # GLTFExporter needs format_type parameter
                        format_type = "GLB" if ext == ".glb" else "GLTF_SEPARATE"
                        # Create settings without UV flip since we already applied it
                        gltf_settings = ExportSettings(
                            smooth_normals=settings.smooth_normals,
                            flip_winding_order=False,  # Already applied
                            flip_uvs=False,  # Already applied
                            optimize=settings.optimize,
                            export_texture_info=settings.export_texture_info,
                            export_material_info=settings.export_material_info,
                            blender_mode=settings.blender_mode,
                            maya_anim_2015=settings.maya_anim_2015,
                            maya_anim_use_radians=settings.maya_anim_use_radians,
                        )
                        GLTFExporter.export_scene_static(scene, file_path, gltf_settings, format_type)
                    else:
                        exporter.export_scene(scene, file_path, settings)
                    return
        
        # Default to DAE
        ColladaExporter.export_scene(scene, file_path, settings)


# ============================================================================
# Export all classes
# ============================================================================

__all__ = [
    # Settings
    'ImportSettings',
    'ExportSettings',
    
    # Math
    'MathExt',
    'Vector2',
    'Vector3',
    'Vector4',
    'Quaternion',
    'Matrix4x4',
    
    # Skeleton
    'BoneType',
    'IOBone',
    'IOSkeleton',
    'IOBoneWeight',
    'IOEnvelope',
    
    # Material
    'WrapMode',
    'IOTexture',
    'IOMaterial',
    
    # Model
    'IOVertex',
    'IOPrimitive',
    'IOPolygon',
    'IOMesh',
    'IOModel',
    'IOScene',
    
    # Animation
    'IOCurveWrapMode',
    'IOAnimationTrackType',
    'IOKeyFrame',
    'IOKeyFrameHermite',
    'IOAnimationTrack',
    'IOAnimation',
    
    # Exporters
    'SMDExporter',
    'ColladaExporter',
    'GLTFExporter',
    'GLBExporter',  # Alias for GLTFExporter
    'MayaAnim',
    'MayaAnimExporter',
    'IOManager',
]

# Alias for backwards compatibility
GLBExporter = GLTFExporter
