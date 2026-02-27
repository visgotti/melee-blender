#!/usr/bin/env python3
"""
Fighter Animation Manager - Python Port

This is a 1:1 port of the C# HSDRaw/Tools/Melee/FighterAJManager.cs
for parsing and managing Melee character animation files.
"""

import struct
import io
from typing import List, Dict, Optional, BinaryIO
from dataclasses import dataclass


@dataclass
class AnimationIndexingData:
    """Data for indexing animations in AJ file"""
    symbol: str = ""
    anim_data_offset: int = 0
    anim_data_size: int = 0
    

class FighterAJManager:
    """
    Manager for fighter animation files.
    Direct port of HSDRaw/Tools/Melee/FighterAJManager.cs
    """
    
    def __init__(self):
        self._animation_indexing: List[AnimationIndexingData] = []
        self._aj_data: bytes = b""
    
    def scan_aj_data(self, aj_data: bytes):
        """
        Scan AJ data and extract animation indexing information.
        Direct port of ScanAJData method.
        """
        self._animation_indexing = []
        self._aj_data = aj_data
        
        if not aj_data:
            return
        
        stream = io.BytesIO(aj_data)
        offset = 0
        
        while offset < len(aj_data):
            stream.seek(offset)
            
            # Read file size (big-endian)
            fsize_data = stream.read(4)
            if len(fsize_data) < 4:
                break
            fsize = struct.unpack('>i', fsize_data)[0]
            
            if fsize == 0 or fsize < 0:
                break
            
            # Align to 0x20
            size = (fsize + 0x1F) & ~0x1F
            
            # Read root offset and calculate string position
            stream.seek(offset + 0x04)
            reloc_offset = struct.unpack('>i', stream.read(4))[0]
            
            stream.seek(offset + 0x08)
            reloc_count = struct.unpack('>i', stream.read(4))[0]
            
            stream.seek(offset + 0x0C)
            root_count = struct.unpack('>i', stream.read(4))[0]
            
            # Calculate string table offset
            string_table_off = 0x20 + reloc_offset + reloc_count * 4 + root_count * 8
            
            if string_table_off >= size:
                offset += size
                continue
            
            # Read symbol name
            stream.seek(offset + string_table_off)
            symbol_bytes = []
            while True:
                b = stream.read(1)
                if not b or b[0] == 0:
                    break
                symbol_bytes.append(b[0])
            symbol = bytes(symbol_bytes).decode('ascii', errors='replace')
            
            # Create indexing data
            indexing = AnimationIndexingData(
                symbol=symbol,
                anim_data_offset=offset,
                anim_data_size=size
            )
            self._animation_indexing.append(indexing)
            
            offset += size
    
    def get_animation_symbols(self) -> List[str]:
        """
        Get list of all animation symbol names.
        Direct port of GetAnimationSymbols method.
        """
        return [a.symbol for a in self._animation_indexing]
    
    def get_animation_data(self, symbol: str) -> Optional[bytes]:
        """
        Get raw animation data for a symbol.
        Direct port of GetAnimationData method.
        """
        for indexing in self._animation_indexing:
            if indexing.symbol == symbol:
                return self._aj_data[
                    indexing.anim_data_offset:
                    indexing.anim_data_offset + indexing.anim_data_size
                ]
        return None
    
    def contains_animation(self, symbol: str) -> bool:
        """Check if animation symbol exists"""
        return any(a.symbol == symbol for a in self._animation_indexing)
    
    @property
    def animation_count(self) -> int:
        """Get number of animations"""
        return len(self._animation_indexing)
