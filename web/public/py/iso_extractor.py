#!/usr/bin/env python3
"""
GameCube ISO Extractor - Cross-Platform Python Implementation

Extracts files from GameCube ISO images. This replaces the Windows-only
mexTool CLI for ISO extraction purposes.

GameCube ISO Format:
- Header at offset 0x0
- FST (File System Table) location stored in header
- All files are big-endian

This implementation supports:
- Standard GameCube ISO format
- Melee-specific file extraction
"""

import os
import struct
import sys
from pathlib import Path
from typing import BinaryIO, Dict, List, Optional, Tuple


class ISOExtractor:
    """
    Extracts files from a GameCube ISO.
    
    The GameCube disc format:
    - Boot info at 0x0 (0x440 bytes)
    - Disc header at 0x0
    - FST offset at 0x424
    - FST size at 0x428
    - DOL offset at 0x420
    """
    
    # Header offsets
    GAME_CODE_OFFSET = 0x00
    GAME_NAME_OFFSET = 0x20
    DOL_OFFSET_ADDR = 0x420
    FST_OFFSET_ADDR = 0x424
    FST_SIZE_ADDR = 0x428
    
    def __init__(self):
        self.files: List[Dict] = []
        self.fst_data: bytes = b''
        self.string_table_offset = 0
        
    def extract_iso(self, iso_path: str, output_dir: str, verbose: bool = True) -> bool:
        """
        Extract all files from a GameCube ISO.
        
        Args:
            iso_path: Path to the ISO file
            output_dir: Directory to extract files to
            verbose: Print progress messages
            
        Returns:
            True if successful, False otherwise
        """
        iso_path = Path(iso_path)
        output_dir = Path(output_dir)
        
        if not iso_path.exists():
            print(f"Error: ISO file not found: {iso_path}")
            return False
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(iso_path, 'rb') as iso:
                # Read and validate header
                if not self._read_header(iso, verbose):
                    return False
                
                # Read the File System Table
                if not self._read_fst(iso, verbose):
                    return False
                
                # Parse the FST entries
                if not self._parse_fst(verbose):
                    return False
                
                # Extract all files
                return self._extract_files(iso, output_dir, verbose)
                
        except Exception as e:
            print(f"Error extracting ISO: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _read_header(self, iso: BinaryIO, verbose: bool) -> bool:
        """Read and validate the ISO header"""
        iso.seek(0)
        
        # Read game code (6 bytes)
        game_code = iso.read(6).decode('ascii', errors='replace')
        
        # Read game name (at offset 0x20, max 64 chars)
        iso.seek(self.GAME_NAME_OFFSET)
        game_name_bytes = iso.read(64)
        game_name = game_name_bytes.split(b'\x00')[0].decode('ascii', errors='replace')
        
        if verbose:
            print(f"Game Code: {game_code}")
            print(f"Game Name: {game_name}")
        
        # Validate it's a Melee ISO (GALE = NTSC, GALP = PAL, GALJ = JP)
        if not game_code.startswith("GAL"):
            print(f"Warning: This doesn't appear to be a Melee ISO (code: {game_code})")
            print("Proceeding anyway...")
        
        # Read FST offset and size
        iso.seek(self.FST_OFFSET_ADDR)
        fst_offset = struct.unpack('>I', iso.read(4))[0]
        fst_size = struct.unpack('>I', iso.read(4))[0]
        
        if verbose:
            print(f"FST Offset: 0x{fst_offset:X}")
            print(f"FST Size: {fst_size} bytes")
        
        self.fst_offset = fst_offset
        self.fst_size = fst_size
        
        return True
    
    def _read_fst(self, iso: BinaryIO, verbose: bool) -> bool:
        """Read the File System Table"""
        iso.seek(self.fst_offset)
        self.fst_data = iso.read(self.fst_size)
        
        if len(self.fst_data) < 12:
            print("Error: FST too small")
            return False
        
        # First entry is the root directory
        # Bytes 8-11 contain the total number of entries
        root_entries = struct.unpack('>I', self.fst_data[8:12])[0]
        
        if verbose:
            print(f"Total FST entries: {root_entries}")
        
        # String table starts after all FST entries
        # Each entry is 12 bytes
        self.string_table_offset = root_entries * 12
        self.num_entries = root_entries
        
        return True
    
    def _parse_fst(self, verbose: bool) -> bool:
        """Parse FST entries into file list"""
        self.files = []
        
        # Directory stack for tracking current path
        dir_stack: List[Tuple[str, int]] = []  # (dir_name, end_index)
        
        for i in range(self.num_entries):
            entry_offset = i * 12
            
            # Read entry
            flags = self.fst_data[entry_offset]
            name_offset = struct.unpack('>I', b'\x00' + self.fst_data[entry_offset + 1:entry_offset + 4])[0]
            offset_or_parent = struct.unpack('>I', self.fst_data[entry_offset + 4:entry_offset + 8])[0]
            size_or_next = struct.unpack('>I', self.fst_data[entry_offset + 8:entry_offset + 12])[0]
            
            # Get filename from string table
            filename = self._get_string(name_offset)
            
            # Pop directories that have ended
            while dir_stack and dir_stack[-1][1] <= i:
                dir_stack.pop()
            
            # Build full path
            if dir_stack:
                full_path = "/".join([d[0] for d in dir_stack]) + "/" + filename
            else:
                full_path = filename
            
            is_directory = (flags & 0x01) != 0
            
            if is_directory:
                if i > 0:  # Skip root entry
                    dir_stack.append((filename, size_or_next))
            else:
                # This is a file
                self.files.append({
                    'name': filename,
                    'path': full_path,
                    'offset': offset_or_parent,
                    'size': size_or_next,
                    'index': i
                })
        
        if verbose:
            print(f"Found {len(self.files)} files to extract")
        
        return True
    
    def _get_string(self, offset: int) -> str:
        """Get a null-terminated string from the string table"""
        start = self.string_table_offset + offset
        end = start
        
        while end < len(self.fst_data) and self.fst_data[end] != 0:
            end += 1
        
        return self.fst_data[start:end].decode('ascii', errors='replace')
    
    def _extract_files(self, iso: BinaryIO, output_dir: Path, verbose: bool) -> bool:
        """Extract all files to the output directory"""
        total = len(self.files)
        extracted = 0
        
        for i, file_info in enumerate(self.files):
            filename = file_info['name']
            file_path = file_info['path']
            offset = file_info['offset']
            size = file_info['size']
            
            # Skip system files we don't need
            if filename.lower() in ['bi2.bin', 'boot.bin', 'fst.bin']:
                continue
            
            # Create output path (flatten directory structure for .dat files)
            if filename.endswith('.dat') or filename.endswith('.usd'):
                out_path = output_dir / filename
            else:
                # Preserve directory structure for other files
                out_path = output_dir / file_path
                out_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Read and write file
            iso.seek(offset)
            file_data = iso.read(size)
            
            with open(out_path, 'wb') as out_file:
                out_file.write(file_data)
            
            extracted += 1
            
            # Progress indicator
            if verbose and (extracted % 100 == 0 or extracted == total):
                print(f"Extracted {extracted}/{total} files...")
        
        if verbose:
            print(f"✓ Extraction complete! {extracted} files extracted to {output_dir}")
        
        return True
    
    def list_files(self, iso_path: str, filter_ext: Optional[str] = None) -> List[Dict]:
        """
        List files in an ISO without extracting.
        
        Args:
            iso_path: Path to the ISO file
            filter_ext: Optional file extension to filter (e.g., '.dat')
            
        Returns:
            List of file info dictionaries
        """
        with open(iso_path, 'rb') as iso:
            self._read_header(iso, verbose=False)
            self._read_fst(iso, verbose=False)
            self._parse_fst(verbose=False)
        
        if filter_ext:
            return [f for f in self.files if f['name'].endswith(filter_ext)]
        return self.files


def main():
    """CLI entry point for testing"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Extract files from a GameCube ISO")
    parser.add_argument("iso_path", help="Path to the ISO file")
    parser.add_argument("-o", "--output", default="./extracted", help="Output directory")
    parser.add_argument("-l", "--list", action="store_true", help="List files only, don't extract")
    parser.add_argument("-q", "--quiet", action="store_true", help="Quiet mode")
    
    args = parser.parse_args()
    
    extractor = ISOExtractor()
    
    if args.list:
        files = extractor.list_files(args.iso_path, filter_ext='.dat')
        print(f"Found {len(files)} .dat files:")
        for f in files[:20]:
            print(f"  {f['name']} ({f['size']} bytes)")
        if len(files) > 20:
            print(f"  ... and {len(files) - 20} more")
    else:
        success = extractor.extract_iso(args.iso_path, args.output, verbose=not args.quiet)
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
