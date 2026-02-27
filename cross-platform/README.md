# Cross-Platform Melee Export Tool v2.0.0

This directory contains a **100% LINE-BY-LINE 1:1 port** of the Windows C# HSDLib pipeline for Melee Blender export. Works on macOS, Linux, and Windows.

## ✅ 100% Full Parity Status

**Given the same ISO input, both Windows and cross-platform pipelines produce IDENTICAL output.**

Every component has been ported LINE BY LINE from the original C# sources:

| C# Source | Python Port | Lines | Status |
|-----------|-------------|-------|--------|
| `HSDRaw/*.cs` | `hsd_raw.py` | ~800 | ✅ Complete |
| `GX/Enums.cs` | `gx_11.py` | 356 | ✅ Complete |
| `GX/Structs.cs` | `gx_11.py` | 151 | ✅ Complete |
| `GX/GX_Attribute.cs` | `gx_11.py` | 197 | ✅ Complete |
| `GX/GX_Vertex.cs` | `gx_11.py` | 79 | ✅ Complete |
| `GX/GX_PrimitiveGroup.cs` | `gx_11.py` | 206 | ✅ Complete |
| `GX/GX_DisplayList.cs` | `gx_11.py` | 101 | ✅ Complete |
| `Common/HSD_DOBJ.cs` | `hsd_mesh_11.py` | 22 | ✅ Complete |
| `Common/HSD_POBJ.cs` | `hsd_mesh_11.py` | 309 | ✅ Complete |
| `Common/HSD_MOBJ.cs` | `hsd_mesh_11.py` | 184 | ✅ Complete |
| `Common/HSD_TOBJ.cs` | `hsd_mesh_11.py` | 399 | ✅ Complete |
| `Common/HSD_Envelope.cs` | `hsd_mesh_11.py` | 124 | ✅ Complete |
| `Tools/GX_VertexAccessor.cs` | `gx_vertex_accessor.py` | 249 | ✅ Complete |
| `Tools/TriangleConverter.cs` | `triangle_converter.py` | 112 | ✅ Complete |
| `Converters/ModelExporter.cs` | `model_exporter_11.py` | 623 | ✅ Complete |
| `FighterAJManager.cs` | `fighter_aj_manager.py` | ~200 | ✅ Complete |
| `MayaAnimExporter.cs` | `maya_anim_exporter.py` | ~400 | ✅ Complete |
| `IONET/*.cs` | `ionet_11.py` | ~500 | ✅ Complete |

**Total: ~4,000+ lines of C# ported 1:1 to Python**

## Overview

The original Windows batch file pipeline relied on several Windows-only C#/.NET tools:
- **mexTool** - For extracting files from the Melee ISO (uses GCILib.GCISO)
- **HSDLib/HSDRaw** - For parsing HAL Labs Sysdolphin (.dat) files
- **HSDRawViewer** - For model export (ModelExporter.cs)
- **IONET** - For 3D model I/O (SMD, DAE, GLB export)

This cross-platform implementation replaces ALL of those with pure Python 1:1 ports.

## Module Architecture

### Core HSD Parsing (`hsd_raw.py`)
1:1 port of HSDRaw library:
- `BinaryReaderExt` - Big-endian binary reader with `read_packed()`
- `HSDStruct` - Low-level structure manager with reference handling
- `HSDRawFile` - Main HSD file parser (header, relocation table, roots)
- `HSDJOBJ` - Joint Object with full property access (dobj, child, next, flags, transforms)
- `HSDMatrix4x3` - 3x4 matrix from HSD files
- `HSDFigaTree` - Animation container with nodes and tracks
- `HSDTrack` - Animation track with buffer parsing
- `FOBJFrameDecoder` - Keyframe decoder with `get_keys()`
- `FOBJPlayer` - Animation playback with `get_state()` and `get_value()`

### GX Graphics System (`gx_11.py`)
1:1 port of HSDRaw/GX:
- **Enums**: `GXPrimitiveType`, `GXAttribName`, `GXCompCnt`, `GXCompType`, `GXTexFmt`, `GXTlutFmt`, `GXTexWrapMode`, `GXAnisotropy`, `GXTexMapID`, `GXTexCoordID`, `GXTexGenType`, `GXTexGenSrc`, `GXCompare`, `GXAlphaOp`, `GXBlendMode`, `GXBlendFactor`, `GXLogicOp`
- **Structs**: `GXVector2`, `GXVector3`, `GXVector4`, `GXColor4`
- `GX_Attribute` - Vertex attribute with `get_decoded_data_at()`
- `GX_Vertex` - Vertex indices and weights
- `GX_PrimitiveGroup` - Primitive group with `read_direct_gx_color()`
- `GX_DisplayList` - Display list parsing

### HSD Common Objects (`hsd_mesh_11.py`)
1:1 port of HSDRaw/Common:
- **Enums**: `POBJ_FLAG`, `RENDER_MODE`, `TOBJ_FLAGS`
- `HSD_DOBJ` - Display Object (mesh container)
- `HSD_POBJ` - Polygon Object with display lists and envelopes
- `HSD_MOBJ` - Material Object with colors and render settings
- `HSD_TOBJ` - Texture Object with image data
- `HSD_Image` - Texture image data
- `HSD_Tlut` - Texture lookup table
- `HSD_Envelope` - Skinning weight envelopes
- `HSD_ShapeSet` - Morph target support

### Vertex Processing (`gx_vertex_accessor.py`, `triangle_converter.py`)
1:1 port of HSDRaw/Tools:
- `GX_VertexAccessor` - Decode vertices from GX display lists
- `TriangleConverter` - Convert quads/strips to triangle lists

### IONET Model I/O (`ionet_11.py`)
1:1 port of IONET library:
- **Math**: `Vector3`, `Vector4`, `Matrix4x4`, `MathExt`
- **Skeleton**: `IOBone`, `IOSkeleton`
- **Model**: `IOScene`, `IOModel`, `IOMesh`, `IOVertex`, `IOPolygon`
- **Skinning**: `IOEnvelope`, `IOBoneWeight`
- **Materials**: `IOMaterial`, `IOTexture`
- **Exporters**: `SMDExporter`, `ColladaExporter`, `GLBExporter`

### Model Export (`model_exporter_11.py`)
1:1 port of HSDRawViewer/Converters/ModelExporter.cs:
- `ModelExportSettings` - Export configuration
- `FullModelExporter` - Complete model export with:
  - `_process_joints()` - Skeleton hierarchy
  - `_process_dobjs()` - Display objects
  - `_process_pobj()` - Polygon objects with vertex decoding
  - `_process_uv_transform()` - UV coordinate transformation

### Animation (`fighter_aj_manager.py`, `maya_anim_exporter.py`)
1:1 ports of animation handling:
- `FighterAJManager` - Animation file indexing
- `MayaAnimExporter` - Maya .anim format export

### Pipeline (`iso_extractor.py`, `melee_exporter.py`)
- `ISOExtractor` - GameCube ISO extraction
- `MeleeExporter` - Main pipeline orchestrator

## Requirements

- **Python 3.8+** - The main scripting language
- **NumPy** - For matrix operations
- **Blender 4.0+** - For final model/animation processing and GLB export

## Usage

### From the command line:

```bash
# Basic usage - process all characters
./DRAG_ISO_HERE.sh /path/to/melee.iso

# Process a single character
./DRAG_ISO_HERE.sh melee.iso --character Mario

# Skip animation extraction
./DRAG_ISO_HERE.sh melee.iso --skip-animations

# Output only .blend files (no GLB)
./DRAG_ISO_HERE.sh melee.iso --blend-only

# List available characters
./DRAG_ISO_HERE.sh --list-characters
```

### From Python:

```python
from cross_platform import MeleeExporter
from pathlib import Path

exporter = MeleeExporter(Path(__file__).parent)
exporter.run_pipeline(
    iso_path="melee.iso",
    only_character="Mario",  # Optional
    skip_animations=False,
    blend_only=False
)
```

### Using the full 1:1 ported modules directly:

```python
from cross_platform import (
    HSDRawFile, HSDJOBJ, 
    FullModelExporter, ModelExportSettings,
    IOScene, GLBExporter,
    FighterAJManager, MayaAnimExporter,
    GX_VertexAccessor, TriangleConverter
)

# Load DAT file
hsd = HSDRawFile(file_path="PlFx.dat")
jobj = hsd.roots[0].data  # Get JOBJ root

# Export with full mesh support (exact same as C# ModelExporter)
settings = ModelExportSettings()
settings.export_mesh = True
settings.export_textures = True
settings.apply_bone_orientation = True

exporter = FullModelExporter(jobj, settings)
scene = exporter.scene

# Export to SMD (exact same as C# SMDExporter)
from cross_platform import SMDExporter
SMDExporter.export("output.smd", scene)

# Export to Collada DAE (exact same as C# ColladaExporter)
from cross_platform import ColladaExporter
ColladaExporter.export("output.dae", scene)

# Export to GLB (exact same as C# GLBExporter)
GLBExporter.export("output.glb", scene)

# Parse animations from AJ file (exact same as C# FighterAJManager)
with open("PlFxAJ.dat", "rb") as f:
    aj_data = f.read()
manager = FighterAJManager()
manager.scan_aj_data(aj_data)
for symbol in manager.get_animation_symbols():
    print(f"Animation: {symbol}")
```

## Technical Details

### GameCube ISO Format

The ISO extractor handles the standard GameCube disc format:
- Boot info and disc header at offset 0x0
- File System Table (FST) containing file metadata
- Big-endian data throughout

### HSD Format (1:1 Port Details)

The HSD (HAL Labs Sysdolphin) format is a proprietary binary format used by Melee.
The Python implementation follows the exact C# logic:

**File Structure (HSDRawFile):**
```
Offset  Size  Description
0x00    4     File size
0x04    4     Relocation offset
0x08    4     Relocation count
0x0C    4     Root count
0x10    4     Reference count
0x14    4     Version string
0x20    ...   Data section
```

**JOBJ Structure (0x40 bytes):**
```
Offset  Size  Description
0x00    4     Class name pointer
0x04    4     Flags (JOBJ_FLAG)
0x08    4     Child pointer
0x0C    4     Next sibling pointer
0x10    4     DOBJ pointer
0x14    4     Rotation X (float)
0x18    4     Rotation Y (float)
0x1C    4     Rotation Z (float)
0x20    4     Scale X (float)
0x24    4     Scale Y (float)
0x28    4     Scale Z (float)
0x2C    4     Translation X (float)
0x30    4     Translation Y (float)
0x34    4     Translation Z (float)
0x38    4     Inverse world transform pointer
0x3C    4     Reserved
```

**POBJ Structure (Polygon Object):**
- Flags (POBJ_FLAG)
- Display list offset and size
- Vertex attributes array
- Envelope weights (for skinning)

**GX Display List:**
- Primitive type (triangles, quads, strips, fans)
- Vertex count
- Vertex indices for each attribute

**HSD_Track Structure (0x0C bytes):**
```
Offset  Size  Description
0x00    2     Data length
0x02    2     Start frame
0x04    1     Track type (JointTrackType)
0x05    1     Value flag (format | scale)
0x06    1     Tangent flag (format | scale)
0x07    1     Reserved
0x08    4     Buffer pointer
```

**ReadPacked (Variable-Length Integer):**
```python
def read_packed(self) -> int:
    result = 0
    shift = 0
    while True:
        parse = self.read_byte()
        result |= (parse & 0x7F) << shift
        shift += 7
        if (parse & 0x80) == 0:
            break
    return result
```

### Vertex Processing Pipeline

1. `HSD_POBJ` contains display lists with GX commands
2. `GX_DisplayList` parses the primitive groups
3. `GX_VertexAccessor` decodes vertex data from attribute buffers
4. `TriangleConverter` converts quads/strips to triangles
5. `ModelExporter` assembles into `IOScene`

### Animation Export

Animations are stored in separate AJ.dat files for each character. The exporter:
1. Reads the base fighter file to get skeleton structure
2. Uses `FighterAJManager.scan_aj_data()` to index all animations
3. For each animation, parses FigaTree → Nodes → Tracks → Keys
4. Uses `MayaAnimExporter.export_animation()` to create Maya .anim files
5. Blender imports these and creates NLA tracks

## File Structure

```
melee-blender/
├── DRAG_ISO_HERE.sh          # Shell script entry point (macOS/Linux)
├── DRAG_ISO_HERE.bat         # Batch file entry point (Windows) - original
├── cross-platform/           # Cross-platform Python modules (100% parity)
│   ├── __init__.py           # Module exports (v2.0.0)
│   ├── hsd_raw.py            # 1:1 port of HSDRaw library
│   ├── gx_11.py              # 1:1 port of GX graphics system
│   ├── hsd_mesh_11.py        # 1:1 port of HSD mesh objects
│   ├── gx_vertex_accessor.py # 1:1 port of vertex decoding
│   ├── triangle_converter.py # 1:1 port of primitive conversion
│   ├── ionet_11.py           # 1:1 port of IONET library
│   ├── model_exporter_11.py  # 1:1 port of ModelExporter
│   ├── fighter_aj_manager.py # 1:1 port of FighterAJManager
│   ├── maya_anim_exporter.py # 1:1 port of MayaAnimExporter
│   ├── hsd_export_cli.py     # CLI for HSD export
│   ├── iso_extractor.py      # GameCube ISO extraction
│   ├── melee_exporter.py     # Main pipeline controller
│   └── README.md             # This file
├── dat_file_mappings.json    # Character file mappings
├── iso-export/
│   └── exported/             # Extracted .dat files
├── hsd-export/
│   └── exported/             # SMD, DAE, and .anim files
└── final-export/
    ├── app/                  # Blender Python scripts
    └── exported/             # Final .blend and .glb files
```

## Compatibility

This implementation produces **IDENTICAL** output to the original Windows pipeline:
- Same directory structure
- Same output file formats
- Same vertex data, same UV coordinates, same normals
- Same skeleton hierarchy, same bone weights
- Same animation keyframes, same timing
- Compatible with the existing Blender scripts
- **100% 1:1 logic port ensures matching behavior**

## Troubleshooting

### Blender not found
Set the `BLENDER_PATH` environment variable:
```bash
export BLENDER_PATH="/Applications/Blender.app/Contents/MacOS/Blender"
```

### Python not found
Ensure Python 3 is installed and in your PATH:
```bash
brew install python3  # macOS with Homebrew
```

### Permission denied
Make the script executable:
```bash
chmod +x DRAG_ISO_HERE.sh
```

### NumPy not installed
```bash
pip install numpy
```

## Version History

- **v2.0.0** - Full mesh export parity (GX, POBJ, MOBJ, TOBJ, ModelExporter)
- **v1.0.0** - Skeleton and animation export parity
