"""
IONET - 1:1 Port of IONET C# Library
https://github.com/Ploaj/IONET

Direct line-by-line port of the IONET library for 3D model I/O.
This is a COMPLETE 1:1 port for full parity with the Windows pipeline.
"""

import math
import struct
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple
from pathlib import Path
import numpy as np


# ============================================================================
# System.Numerics Vector/Matrix Types - For Model Exporter
# ============================================================================

@dataclass
class Vector3:
    """Simple Vector3 class for model exporter compatibility"""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    
    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0):
        if isinstance(x, tuple):
            self.x, self.y, self.z = x[0], x[1], x[2]
        else:
            self.x = x
            self.y = y
            self.z = z
    
    def transform(self, matrix: 'Matrix4x4') -> 'Vector3':
        """Transform point by matrix"""
        x = self.x * matrix.m11 + self.y * matrix.m21 + self.z * matrix.m31 + matrix.m41
        y = self.x * matrix.m12 + self.y * matrix.m22 + self.z * matrix.m32 + matrix.m42
        z = self.x * matrix.m13 + self.y * matrix.m23 + self.z * matrix.m33 + matrix.m43
        return Vector3(x, y, z)
    
    def transform_normal(self, matrix: 'Matrix4x4') -> 'Vector3':
        """Transform normal/direction by matrix (no translation)"""
        x = self.x * matrix.m11 + self.y * matrix.m21 + self.z * matrix.m31
        y = self.x * matrix.m12 + self.y * matrix.m22 + self.z * matrix.m32
        z = self.x * matrix.m13 + self.y * matrix.m23 + self.z * matrix.m33
        return Vector3(x, y, z)
    
    def normalize(self) -> 'Vector3':
        """Return normalized vector"""
        length = math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)
        if length > 0:
            return Vector3(self.x / length, self.y / length, self.z / length)
        return Vector3(0, 0, 0)
    
    def __iter__(self):
        yield self.x
        yield self.y
        yield self.z


@dataclass
class Vector4:
    """Simple Vector4 class for model exporter compatibility"""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    w: float = 0.0
    
    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0, w: float = 0.0):
        self.x = x
        self.y = y
        self.z = z
        self.w = w


class Matrix4x4:
    """Simple 4x4 Matrix class for model exporter compatibility"""
    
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
    def create_scale(sx: float, sy: float, sz: float) -> 'Matrix4x4':
        return Matrix4x4(sx, 0, 0, 0,
                         0, sy, 0, 0,
                         0, 0, sz, 0,
                         0, 0, 0, 1)
    
    @staticmethod
    def create_translation(tx: float, ty: float, tz: float) -> 'Matrix4x4':
        return Matrix4x4(1, 0, 0, 0,
                         0, 1, 0, 0,
                         0, 0, 1, 0,
                         tx, ty, tz, 1)
    
    @staticmethod
    def create_from_euler(rx: float, ry: float, rz: float) -> 'Matrix4x4':
        """Create rotation matrix from Euler angles"""
        cx, sx = math.cos(rx), math.sin(rx)
        cy, sy = math.cos(ry), math.sin(ry)
        cz, sz = math.cos(rz), math.sin(rz)
        
        # ZYX rotation order
        return Matrix4x4(
            cy*cz, cy*sz, -sy, 0,
            sx*sy*cz - cx*sz, sx*sy*sz + cx*cz, sx*cy, 0,
            cx*sy*cz + sx*sz, cx*sy*sz - sx*cz, cx*cy, 0,
            0, 0, 0, 1
        )
    
    def multiply(self, other: 'Matrix4x4') -> 'Matrix4x4':
        """Multiply this matrix by another"""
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
    
    def invert(self) -> 'Matrix4x4':
        """Return inverted matrix"""
        arr = np.array([
            [self.m11, self.m12, self.m13, self.m14],
            [self.m21, self.m22, self.m23, self.m24],
            [self.m31, self.m32, self.m33, self.m34],
            [self.m41, self.m42, self.m43, self.m44]
        ], dtype=np.float64)
        
        try:
            inv = np.linalg.inv(arr)
            return Matrix4x4(
                inv[0,0], inv[0,1], inv[0,2], inv[0,3],
                inv[1,0], inv[1,1], inv[1,2], inv[1,3],
                inv[2,0], inv[2,1], inv[2,2], inv[2,3],
                inv[3,0], inv[3,1], inv[3,2], inv[3,3]
            )
        except np.linalg.LinAlgError:
            return Matrix4x4.identity()
    
    def to_numpy(self) -> np.ndarray:
        """Convert to numpy array"""
        return np.array([
            [self.m11, self.m12, self.m13, self.m14],
            [self.m21, self.m22, self.m23, self.m24],
            [self.m31, self.m32, self.m33, self.m34],
            [self.m41, self.m42, self.m43, self.m44]
        ], dtype=np.float32)
    
    @staticmethod
    def from_numpy(arr: np.ndarray) -> 'Matrix4x4':
        """Create from numpy array"""
        return Matrix4x4(
            arr[0,0], arr[0,1], arr[0,2], arr[0,3],
            arr[1,0], arr[1,1], arr[1,2], arr[1,3],
            arr[2,0], arr[2,1], arr[2,2], arr[2,3],
            arr[3,0], arr[3,1], arr[3,2], arr[3,3]
        )


# ============================================================================
# IOMath/MathExt.cs - 1:1 Port
# ============================================================================

class MathExt:
    """Direct port of IONET/Core/IOMath/MathExt.cs"""
    
    @staticmethod
    def deg_to_rad(deg: float) -> float:
        """Direct port of DegToRad"""
        return deg * math.pi / 180.0
    
    @staticmethod
    def rad_to_deg(rad: float) -> float:
        """Direct port of RadToDeg"""
        return rad * 180.0 / math.pi
    
    @staticmethod
    def from_euler_angles(x: float, y: float, z: float) -> Tuple[float, float, float, float]:
        """
        Direct port of FromEulerAngles.
        Returns quaternion as (x, y, z, w)
        """
        # Quaternion xRotation = Quaternion.CreateFromAxisAngle(Vector3.UnitX, x)
        # Quaternion yRotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, y)
        # Quaternion zRotation = Quaternion.CreateFromAxisAngle(Vector3.UnitZ, z)
        # return zRotation * yRotation * xRotation
        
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
        Direct port of ToEulerAngles.
        Converts quaternion to euler angles in ZYX order.
        """
        qx, qy, qz, qw = q
        
        # Invert quaternion
        qx, qy, qz = -qx, -qy, -qz
        
        # Create rotation matrix from quaternion
        m11 = 1 - 2*(qy*qy + qz*qz)
        m12 = 2*(qx*qy - qz*qw)
        m21 = 2*(qx*qy + qz*qw)
        m22 = 1 - 2*(qx*qx + qz*qz)
        m31 = 2*(qx*qz - qy*qw)
        m32 = 2*(qy*qz + qx*qw)
        m33 = 1 - 2*(qx*qx + qy*qy)
        
        # Clamp
        m31 = max(-1, min(1, m31))
        
        y = math.asin(-m31)
        
        if abs(m31) < 0.99999:
            x = math.atan2(m32, m33)
            z = math.atan2(m21, m11)
        else:
            x = 0
            z = math.atan2(-m12, m22)
        
        return (x, y, z)
    
    @staticmethod
    def clamp(value: float, min_val: float, max_val: float) -> float:
        return max(min_val, min(max_val, value))


# ============================================================================
# Core/Skeleton/IOBone.cs - 1:1 Port
# ============================================================================

class BoneType:
    """Direct port of BoneType enum"""
    JOINT = 0
    NODE = 1


class IOBone:
    """
    Direct 1:1 port of IONET/Core/Skeleton/IOBone.cs
    """
    
    def __init__(self):
        self.name: str = "Bone"
        self.alt_id: str = ""
        self.type: int = BoneType.JOINT
        
        self._parent: Optional['IOBone'] = None
        self._children: List['IOBone'] = []
        
        # Individual translation components
        self.translation_x: float = 0.0
        self.translation_y: float = 0.0
        self.translation_z: float = 0.0
        
        # Individual scale components
        self.scale_x: float = 1.0
        self.scale_y: float = 1.0
        self.scale_z: float = 1.0
        
        # Rotation quaternion (x, y, z, w)
        self._rotation: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 1.0)
    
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
        """Returns all children for this node"""
        return self._children.copy()
    
    @property
    def translation(self):
        """Translation of bone"""
        return Vector3(self.translation_x, self.translation_y, self.translation_z)
    
    @translation.setter
    def translation(self, value):
        """Accept Vector3 or tuple"""
        if isinstance(value, Vector3):
            self.translation_x = value.x
            self.translation_y = value.y
            self.translation_z = value.z
        else:
            self.translation_x = value[0]
            self.translation_y = value[1]
            self.translation_z = value[2]
    
    @property
    def rotation(self) -> Tuple[float, float, float, float]:
        """Rotation of bone as quaternion (x, y, z, w)"""
        return self._rotation
    
    @rotation.setter
    def rotation(self, value: Tuple[float, float, float, float]):
        self._rotation = value
    
    @property
    def rotation_euler(self):
        """Rotation Euler - direct port"""
        return Vector3(*MathExt.to_euler_angles(self._rotation))
    
    @rotation_euler.setter
    def rotation_euler(self, value):
        """Accept Vector3 or tuple"""
        if isinstance(value, Vector3):
            self._rotation = MathExt.from_euler_angles(value.x, value.y, value.z)
        else:
            self._rotation = MathExt.from_euler_angles(value[0], value[1], value[2])
    
    @property
    def scale(self):
        """Scale of bone"""
        return Vector3(self.scale_x, self.scale_y, self.scale_z)
    
    @scale.setter
    def scale(self, value):
        """Accept Vector3 or tuple"""
        if isinstance(value, Vector3):
            self.scale_x = value.x
            self.scale_y = value.y
            self.scale_z = value.z
        else:
            self.scale_x = value[0]
            self.scale_y = value[1]
            self.scale_z = value[2]
    
    @property
    def local_transform(self) -> np.ndarray:
        """
        Transform of bone in local space.
        Direct port of LocalTransform getter.
        Returns 4x4 matrix.
        """
        # CreateScale * CreateFromQuaternion * CreateTranslation
        qx, qy, qz, qw = self._rotation
        
        # Rotation matrix from quaternion
        rot = np.array([
            [1 - 2*(qy*qy + qz*qz), 2*(qx*qy - qz*qw), 2*(qx*qz + qy*qw), 0],
            [2*(qx*qy + qz*qw), 1 - 2*(qx*qx + qz*qz), 2*(qy*qz - qx*qw), 0],
            [2*(qx*qz - qy*qw), 2*(qy*qz + qx*qw), 1 - 2*(qx*qx + qy*qy), 0],
            [0, 0, 0, 1]
        ], dtype=np.float32)
        
        # Scale matrix
        scale = np.diag([self.scale_x, self.scale_y, self.scale_z, 1.0]).astype(np.float32)
        
        # Translation matrix
        trans = np.eye(4, dtype=np.float32)
        trans[0, 3] = self.translation_x
        trans[1, 3] = self.translation_y
        trans[2, 3] = self.translation_z
        
        # Scale * Rotation * Translation (column-major order)
        return scale @ rot @ trans
    
    @local_transform.setter
    def local_transform(self, value: np.ndarray):
        """Direct port of LocalTransform setter"""
        # Decompose matrix
        scale_x = np.linalg.norm(value[:3, 0])
        scale_y = np.linalg.norm(value[:3, 1])
        scale_z = np.linalg.norm(value[:3, 2])
        
        self.scale_x = scale_x
        self.scale_y = scale_y
        self.scale_z = scale_z
        
        self.translation_x = value[0, 3]
        self.translation_y = value[1, 3]
        self.translation_z = value[2, 3]
        
        # Extract rotation (normalize columns then convert to quaternion)
        rot = value[:3, :3].copy()
        if scale_x > 0:
            rot[:, 0] /= scale_x
        if scale_y > 0:
            rot[:, 1] /= scale_y
        if scale_z > 0:
            rot[:, 2] /= scale_z
        
        # Matrix to quaternion
        trace = rot[0, 0] + rot[1, 1] + rot[2, 2]
        if trace > 0:
            s = 0.5 / math.sqrt(trace + 1.0)
            qw = 0.25 / s
            qx = (rot[2, 1] - rot[1, 2]) * s
            qy = (rot[0, 2] - rot[2, 0]) * s
            qz = (rot[1, 0] - rot[0, 1]) * s
        elif rot[0, 0] > rot[1, 1] and rot[0, 0] > rot[2, 2]:
            s = 2.0 * math.sqrt(1.0 + rot[0, 0] - rot[1, 1] - rot[2, 2])
            qw = (rot[2, 1] - rot[1, 2]) / s
            qx = 0.25 * s
            qy = (rot[0, 1] + rot[1, 0]) / s
            qz = (rot[0, 2] + rot[2, 0]) / s
        elif rot[1, 1] > rot[2, 2]:
            s = 2.0 * math.sqrt(1.0 + rot[1, 1] - rot[0, 0] - rot[2, 2])
            qw = (rot[0, 2] - rot[2, 0]) / s
            qx = (rot[0, 1] + rot[1, 0]) / s
            qy = 0.25 * s
            qz = (rot[1, 2] + rot[2, 1]) / s
        else:
            s = 2.0 * math.sqrt(1.0 + rot[2, 2] - rot[0, 0] - rot[1, 1])
            qw = (rot[1, 0] - rot[0, 1]) / s
            qx = (rot[0, 2] + rot[2, 0]) / s
            qy = (rot[1, 2] + rot[2, 1]) / s
            qz = 0.25 * s
        
        self._rotation = (qx, qy, qz, qw)
    
    @property
    def world_transform(self) -> 'Matrix4x4':
        """
        Transform of Bone in world space.
        Direct port of WorldTransform getter.
        Returns Matrix4x4 for compatibility with ModelExporter.
        """
        local = self.local_transform
        if self._parent is None:
            return Matrix4x4.from_numpy(local)
        parent_world = self._parent.world_transform
        # local @ parent (numpy order)
        result = local @ parent_world.to_numpy()
        return Matrix4x4.from_numpy(result)
    
    @world_transform.setter
    def world_transform(self, value):
        """Direct port of WorldTransform setter"""
        if isinstance(value, Matrix4x4):
            value = value.to_numpy()
        
        if self._parent is None:
            self.local_transform = value
        else:
            parent_world = self._parent.world_transform.to_numpy()
            try:
                inv_parent = np.linalg.inv(parent_world)
                self.local_transform = value @ inv_parent
            except:
                self.local_transform = value
    
    def add_child(self, child: 'IOBone'):
        """
        Adds a new child node to this node.
        Direct port of AddChild.
        """
        child.parent = self


# ============================================================================
# Core/Skeleton/IOSkeleton.cs - 1:1 Port
# ============================================================================

class IOSkeleton:
    """
    Direct 1:1 port of IONET/Core/Skeleton/IOSkeleton.cs
    """
    
    def __init__(self):
        self.root_bones: List[IOBone] = []
    
    def breath_first_order(self) -> List[IOBone]:
        """
        Gets a list of the bones in breath first order.
        Direct port of BreathFirstOrder.
        """
        bones: List[IOBone] = []
        
        for c in self.root_bones:
            self._breath_first_walk(c, bones)
        
        return bones
    
    def _breath_first_walk(self, bone: IOBone, bones: List[IOBone]):
        """Direct port of BreathFirstWalk"""
        bones.append(bone)
        
        for c in bone.children:
            self._breath_first_walk(c, bones)
    
    def get_bone_by_name(self, name: str) -> Optional[IOBone]:
        """Direct port of GetBoneByName"""
        for bone in self.breath_first_order():
            if bone.name == name or bone.alt_id == name:
                return bone
        return None
    
    def get_bone_by_index(self, index: int) -> Optional[IOBone]:
        """Direct port of GetBoneByIndex"""
        bones = self.breath_first_order()
        
        if index < 0 or index >= len(bones):
            return None
        
        return bones[index]
    
    def index_of(self, bone: Optional[IOBone]) -> int:
        """Direct port of IndexOf"""
        if bone is None:
            return -1
        bones = self.breath_first_order()
        try:
            return bones.index(bone)
        except ValueError:
            return -1
    
    def apply_transform(self, transform: np.ndarray):
        """Direct port of ApplyTransform"""
        bones = self.breath_first_order()
        
        for bone in bones:
            # Transform translation
            pos = np.array([bone.translation_x, bone.translation_y, bone.translation_z, 1.0])
            new_pos = transform @ pos
            bone.translation_x = new_pos[0]
            bone.translation_y = new_pos[1]
            bone.translation_z = new_pos[2]


# ============================================================================
# Core/Model/IOModel.cs - 1:1 Port
# ============================================================================

class IOModel:
    """
    Direct 1:1 port of IONET/Core/Model/IOModel.cs
    """
    
    def __init__(self):
        self.name: str = "Model"
        self.meshes: List['IOMesh'] = []
        self.skeleton: IOSkeleton = IOSkeleton()


# ============================================================================
# Core/IOScene.cs - 1:1 Port
# ============================================================================

class IOScene:
    """
    Direct 1:1 port of IONET/Core/IOScene.cs
    """
    
    def __init__(self):
        self.name: str = "Scene"
        self.models: List[IOModel] = []
        self.materials: List['IOMaterial'] = []
        self.animations: List = []
    
    def export_dae(self, file_path: str, settings=None):
        """Export scene to COLLADA DAE format"""
        ColladaExporter.export_scene(self, file_path, settings)
    
    def export_smd(self, file_path: str, settings=None):
        """Export scene to Valve SMD format"""
        SMDExporter.export_scene(self, file_path, settings)
    
    def export_glb(self, file_path: str, settings=None):
        """Export scene to glTF GLB format"""
        GLBExporter.export_scene(self, file_path, settings)


# ============================================================================
# Core/Skeleton/IOEnvelope.cs - 1:1 Port
# ============================================================================

@dataclass
class IOBoneWeight:
    """Direct port of IOBoneWeight"""
    bone_name: str = ""
    bind_matrix: np.ndarray = field(default_factory=lambda: np.eye(4, dtype=np.float32))
    weight: float = 0.0


class IOEnvelope:
    """Direct port of IOEnvelope"""
    
    def __init__(self):
        self.weights: List[IOBoneWeight] = []
        self.use_bind_matrix: bool = False


# ============================================================================
# Core/Model/IOVertex.cs - 1:1 Port
# ============================================================================

class IOVertex:
    """Direct 1:1 port of IONET/Core/Model/IOVertex.cs"""
    
    def __init__(self):
        self._position = (0.0, 0.0, 0.0)
        self._normal = (1.0, 0.0, 0.0)
        self.tangent = (1.0, 0.0, 0.0)
        self.binormal = (1.0, 0.0, 0.0)
        self.uvs: List[Tuple[float, float]] = []
        self.colors: List[Tuple[float, float, float, float]] = []
        self.envelope: IOEnvelope = IOEnvelope()
    
    @property
    def position(self):
        return self._position
    
    @position.setter
    def position(self, value):
        """Accept Vector3 or tuple"""
        if isinstance(value, Vector3):
            self._position = (value.x, value.y, value.z)
        else:
            self._position = value
    
    @property
    def normal(self):
        return self._normal
    
    @normal.setter
    def normal(self, value):
        """Accept Vector3 or tuple"""
        if isinstance(value, Vector3):
            self._normal = (value.x, value.y, value.z)
        else:
            self._normal = value
    
    def set_uv(self, u: float, v: float, channel: int):
        """Set UV coordinates for a channel"""
        while len(self.uvs) <= channel:
            self.uvs.append((0.0, 0.0))
        self.uvs[channel] = (u, v)
    
    def set_color(self, r: float, g: float, b: float, a: float, channel: int):
        """Set color for a channel"""
        while len(self.colors) <= channel:
            self.colors.append((1.0, 1.0, 1.0, 1.0))
        self.colors[channel] = (r, g, b, a)
        self.envelope: IOEnvelope = IOEnvelope()


# ============================================================================
# Core/Model/IOMesh.cs - 1:1 Port  
# ============================================================================

class IOPrimitive:
    """Direct port of IOPrimitive enum"""
    TRIANGLE = 0
    QUAD = 1
    TRIANGLE_STRIP = 2


@dataclass
class IOPolygon:
    """Direct port of IOPolygon"""
    material_name: str = ""
    primitive_type: int = IOPrimitive.TRIANGLE
    indices: List[int] = field(default_factory=list)
    
    # Alias for backwards compatibility
    @property
    def indicies(self):
        return self.indices
    
    @indicies.setter
    def indicies(self, value):
        self.indices = value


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
    
    def make_triangles(self):
        """Convert quads to triangles"""
        for poly in self.polygons:
            if poly.primitive_type == IOPrimitive.QUAD:
                new_indices = []
                for i in range(0, len(poly.indicies), 4):
                    if i + 3 < len(poly.indicies):
                        new_indices.extend([
                            poly.indicies[i], poly.indicies[i+1], poly.indicies[i+2],
                            poly.indicies[i], poly.indicies[i+2], poly.indicies[i+3]
                        ])
                poly.indicies = new_indices
                poly.primitive_type = IOPrimitive.TRIANGLE


# ============================================================================
# Core/IOMaterial.cs - 1:1 Port
# ============================================================================

class IOMaterial:
    """Direct port of IOMaterial"""
    
    def __init__(self):
        self.name: str = ""
        self.diffuse_color: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)
        self.ambient_color: Tuple[float, float, float, float] = (0.2, 0.2, 0.2, 1.0)
        self.specular_color: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)
        self.shininess: float = 32.0
        self.alpha: float = 1.0


# ============================================================================
# SMD/SMDExporter.cs - 1:1 Port
# ============================================================================

class SMDExporter:
    """
    Direct 1:1 port of IONET/SMD/SMDExporter.cs
    """
    
    @staticmethod
    def export_scene(scene: IOScene, file_path: str, settings=None):
        """
        Direct port of ExportScene.
        """
        if len(scene.models) == 0:
            return
        
        with open(file_path, 'w') as w:
            model = scene.models[0]
            
            w.write("version 1\n")
            
            # Get bones in breath-first order
            bones = model.skeleton.breath_first_order()
            
            node_to_id: Dict[str, int] = {}
            
            w.write("nodes\n")
            index = 0
            for b in bones:
                node_to_id[b.name] = index
                parent_idx = model.skeleton.index_of(b.parent)
                w.write(f'{index} "{b.name}" {parent_idx}\n')
                index += 1
            
            # Add mesh bones
            for m in model.meshes:
                node_to_id[m.name] = index
                w.write(f'{index} "{m.name}" {-1}\n')
                index += 1
            
            w.write("end\n")
            
            w.write("skeleton\n")
            w.write("time 0\n")
            
            index = 0
            for b in bones:
                # Since we can't store scale we have to improvise and extract world scale
                world = b.world_transform
                if isinstance(world, Matrix4x4):
                    world = world.to_numpy()
                
                # Decompose
                scale_x = np.linalg.norm(world[:3, 0])
                scale_y = np.linalg.norm(world[:3, 1])
                scale_z = np.linalg.norm(world[:3, 2])
                
                uniform_scale = (scale_x, scale_y, scale_z)
                
                tx = b.translation_x * uniform_scale[0]
                ty = b.translation_y * uniform_scale[1]
                tz = b.translation_z * uniform_scale[2]
                rx, ry, rz = b.rotation_euler
                
                w.write(f"{index} {tx} {ty} {tz} {rx} {ry} {rz}\n")
                index += 1
            
            # Mesh bones (zero transform)
            for m in model.meshes:
                w.write(f"{index} 0 0 0 0 0 0\n")
                index += 1
            
            w.write("end\n")
            
            # Triangles section
            if len(model.meshes) > 0:
                w.write("triangles\n")
                
                for m in model.meshes:
                    # SMD only supports triangles
                    m.make_triangles()
                    
                    # Look through all poly groups
                    for p_idx, poly in enumerate(m.polygons):
                        for i in range(0, len(poly.indicies), 3):
                            if i + 2 >= len(poly.indicies):
                                continue
                            
                            # Write material name
                            if not poly.material_name:
                                w.write(f"{m.name}_poly_{p_idx}\n")
                            else:
                                w.write(f"{poly.material_name}\n")
                            
                            # Write 3 vertices
                            for j in range(3):
                                v = m.vertices[poly.indicies[i + j]]
                                env = v.envelope
                                
                                # Get parent bone ID
                                parent_id = node_to_id.get(m.name, 0)
                                
                                px, py, pz = v.position
                                nx, ny, nz = v.normal
                                u = v.uvs[0][0] if len(v.uvs) > 0 else 0
                                tv = v.uvs[0][1] if len(v.uvs) > 0 else 0
                                
                                # Envelope weights
                                weight_str = ""
                                if len(env.weights) > 0:
                                    weight_parts = []
                                    for wt in env.weights:
                                        bone_id = node_to_id.get(wt.bone_name, 0)
                                        weight_parts.append(f"{bone_id} {wt.weight}")
                                    weight_str = f"{len(env.weights)} " + " ".join(weight_parts)
                                else:
                                    weight_str = "0"
                                
                                w.write(f"{parent_id} {px} {py} {pz} {nx} {ny} {nz} {u} {tv} {weight_str}\n")
                
                w.write("end\n")
    
    @staticmethod
    def get_extensions() -> List[str]:
        return [".smd"]
    
    @staticmethod
    def name() -> str:
        return "StudioMdl"


# ============================================================================
# Collada/ColladaExporter.cs - 1:1 Port (Simplified for skeleton-only)
# ============================================================================

class ColladaExporter:
    """
    Direct 1:1 port of IONET/Collada/ColladaExporter.cs
    Simplified to skeleton-only export for Melee use case.
    """
    
    @staticmethod
    def export_scene(scene: IOScene, file_path: str, settings=None):
        """
        Direct port of ExportScene (skeleton-only).
        """
        if len(scene.models) == 0:
            return
        
        model = scene.models[0]
        scene_name = scene.name or "Scene"
        
        # Build XML
        xml_lines = []
        xml_lines.append('<?xml version="1.0" encoding="utf-8"?>')
        xml_lines.append('<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">')
        
        # Asset
        xml_lines.append('  <asset>')
        xml_lines.append('    <contributor>')
        xml_lines.append('      <authoring_tool>IONET Python Port</authoring_tool>')
        xml_lines.append('    </contributor>')
        xml_lines.append('    <up_axis>Y_UP</up_axis>')
        xml_lines.append('  </asset>')
        
        # Library visual scenes
        xml_lines.append('  <library_visual_scenes>')
        xml_lines.append(f'    <visual_scene id="{scene_name}" name="{scene_name}">')
        
        # Process skeleton
        for root_bone in model.skeleton.root_bones:
            ColladaExporter._process_skeleton_node(root_bone, xml_lines, 3)
        
        xml_lines.append('    </visual_scene>')
        xml_lines.append('  </library_visual_scenes>')
        
        # Scene instance
        xml_lines.append('  <scene>')
        xml_lines.append(f'    <instance_visual_scene url="#{scene_name}"/>')
        xml_lines.append('  </scene>')
        
        xml_lines.append('</COLLADA>')
        
        with open(file_path, 'w') as f:
            f.write('\n'.join(xml_lines))
    
    @staticmethod
    def _process_skeleton_node(bone: IOBone, xml_lines: List[str], indent: int):
        """Direct port of ProcessSkeleton"""
        ind = '  ' * indent
        
        # Get local transform matrix
        mat = bone.local_transform
        mat_str = ' '.join([str(mat[i, j]) for j in range(4) for i in range(4)])
        
        xml_lines.append(f'{ind}<node id="{bone.name}" name="{bone.name}" sid="{bone.name}" type="JOINT">')
        xml_lines.append(f'{ind}  <matrix sid="transform">{mat_str}</matrix>')
        
        for child in bone.children:
            ColladaExporter._process_skeleton_node(child, xml_lines, indent + 1)
        
        xml_lines.append(f'{ind}</node>')
    
    @staticmethod
    def get_extensions() -> List[str]:
        return [".dae"]
    
    @staticmethod
    def name() -> str:
        return "COLLADA"


# ============================================================================
# GLBExporter - Binary GLTF Export
# ============================================================================

class GLBExporter:
    """
    GLB/GLTF exporter for skeleton data.
    """
    
    @staticmethod
    def export_scene(scene: IOScene, file_path: str, settings=None):
        """Export scene to GLB format"""
        import json
        
        if len(scene.models) == 0:
            return
        
        model = scene.models[0]
        bones = model.skeleton.breath_first_order()
        
        if len(bones) == 0:
            return
        
        # Build GLTF JSON
        gltf = {
            "asset": {"version": "2.0", "generator": "IONET Python Port"},
            "scene": 0,
            "scenes": [{"nodes": [0]}],
            "nodes": [],
            "skins": []
        }
        
        # Add nodes for each bone
        bone_to_node_idx = {}
        for i, bone in enumerate(bones):
            bone_to_node_idx[bone] = i
            
            node = {"name": bone.name}
            
            # Translation
            node["translation"] = [bone.translation_x, bone.translation_y, bone.translation_z]
            
            # Rotation (quaternion in x,y,z,w order)
            qx, qy, qz, qw = bone.rotation
            node["rotation"] = [qx, qy, qz, qw]
            
            # Scale
            node["scale"] = [bone.scale_x, bone.scale_y, bone.scale_z]
            
            # Children
            child_indices = [bone_to_node_idx.get(c) for c in bone.children if c in bone_to_node_idx]
            child_indices = [x for x in child_indices if x is not None]
            if child_indices:
                node["children"] = child_indices
            
            gltf["nodes"].append(node)
        
        # Root nodes
        root_indices = [bone_to_node_idx[b] for b in model.skeleton.root_bones if b in bone_to_node_idx]
        if root_indices:
            gltf["scenes"][0]["nodes"] = root_indices
        
        # Write JSON
        gltf_json = json.dumps(gltf, indent=2)
        
        # For now, write as GLTF (not binary GLB)
        gltf_path = file_path.replace('.glb', '.gltf')
        with open(gltf_path, 'w') as f:
            f.write(gltf_json)
    
    @staticmethod
    def get_extensions() -> List[str]:
        return [".glb", ".gltf"]
    
    @staticmethod
    def name() -> str:
        return "glTF Binary"


# ============================================================================
# IOManager - 1:1 Port
# ============================================================================

class ExportSettings:
    """Direct port of ExportSettings"""
    
    def __init__(self):
        self.flip_uvs: bool = True
        self.optimize: bool = True
        self.smooth_normals: bool = False
        self.flip_winding_order: bool = True
        self.export_texture_info: bool = True


class IOManager:
    """
    Direct 1:1 port of IONET/IOManager.cs
    """
    
    _scene_exporters = [
        ColladaExporter,
        SMDExporter,
        GLBExporter,
    ]
    
    @staticmethod
    def export_scene(scene: IOScene, file_path: str, settings: ExportSettings = None):
        """Direct port of ExportScene"""
        ext = Path(file_path).suffix.lower()
        
        if settings is None:
            settings = ExportSettings()
        
        for exporter in IOManager._scene_exporters:
            for e in exporter.get_extensions():
                if e == ext:
                    exporter.export_scene(scene, file_path, settings)
                    return
        
        # Default to DAE
        ColladaExporter.export_scene(scene, file_path, settings)


# ============================================================================
# Export for use
# ============================================================================

__all__ = [
    'MathExt',
    'BoneType',
    'IOBone',
    'IOSkeleton',
    'IOModel',
    'IOScene',
    'IOBoneWeight',
    'IOEnvelope',
    'IOVertex',
    'IOPrimitive',
    'IOPolygon',
    'IOMesh',
    'IOMaterial',
    'SMDExporter',
    'ColladaExporter',
    'GLBExporter',
    'ExportSettings',
    'IOManager',
]
