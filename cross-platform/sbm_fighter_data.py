"""
SBM_FighterData - 1:1 Port from C# HSDRaw/Melee/Pl/SBM_FighterData.cs

Direct line-by-line port of the fighter data structures.
These are used to look up animation names and offsets in the action table.
"""

import struct
from typing import List, Optional, TYPE_CHECKING
from dataclasses import dataclass

if TYPE_CHECKING:
    from .hsd_raw import HSDStruct


# ============================================================================
# SBM_FighterAction.cs - 1:1 Port
# ============================================================================

class SBM_FighterAction:
    """
    Direct port of SBM_FighterAction class.
    Represents a single fighter action entry in the action table.
    """
    TrimmedSize = 0x18
    
    def __init__(self, struct_data=None):
        self._s = struct_data
    
    @property
    def name(self) -> Optional[str]:
        """
        Gets the animation symbol name.
        Direct port of Name property getter.
        """
        if self._s is None:
            return None
        
        buffer = self._s.get_buffer(0x00)
        if buffer is None:
            return None
        
        # Read null-terminated string
        result = []
        for b in buffer:
            if b == 0:
                break
            result.append(chr(b))
        
        return ''.join(result) if result else None
    
    @property
    def animation_offset(self) -> int:
        """Offset of animation data in AJ file"""
        if self._s is None:
            return 0
        return self._s.get_int32(0x04)
    
    @property
    def animation_size(self) -> int:
        """Size of animation data"""
        if self._s is None:
            return 0
        return self._s.get_int32(0x08)
    
    @property
    def flags(self) -> int:
        """Action flags"""
        if self._s is None:
            return 0
        return self._s.get_int32(0x10)


# ============================================================================
# SBM_FighterActionTable.cs - 1:1 Port
# ============================================================================

class SBM_FighterActionTable:
    """
    Direct port of SBM_FighterActionTable class.
    Contains the array of fighter action entries.
    """
    
    def __init__(self, struct_data=None):
        self._s = struct_data
    
    @property
    def count(self) -> int:
        """Number of actions in the table"""
        if self._s is None:
            return 0
        return self._s.length // 0x18
    
    @property
    def commands(self) -> List[SBM_FighterAction]:
        """
        Get all fighter actions as a list.
        Direct port of Commands property getter.
        """
        result = []
        for i in range(self.count):
            action = SBM_FighterAction()
            action._s = self._s.get_embedded_struct(i * 0x18, 0x18)
            result.append(action)
        return result


# ============================================================================
# SBM_FighterData.cs - 1:1 Port
# ============================================================================

class SBM_FighterData:
    """
    Direct port of SBM_FighterData class.
    The root fighter data structure containing the action table and other data.
    """
    TrimmedSize = 0x60
    
    def __init__(self, struct_data=None):
        self._s = struct_data
    
    @property
    def fighter_action_table(self) -> Optional[SBM_FighterActionTable]:
        """
        Gets the fighter action table.
        Located at offset 0x0C in the structure.
        """
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x0C)
        if ref_struct is None:
            return None
        return SBM_FighterActionTable(ref_struct)
    
    @property
    def demo_action_table(self) -> Optional[SBM_FighterActionTable]:
        """
        Gets the demo action table.
        Located at offset 0x14 in the structure.
        """
        if self._s is None:
            return None
        ref_struct = self._s.get_reference(0x14)
        if ref_struct is None:
            return None
        return SBM_FighterActionTable(ref_struct)


__all__ = ['SBM_FighterData', 'SBM_FighterActionTable', 'SBM_FighterAction']
