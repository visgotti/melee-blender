# Melee Blender Export Tool

A tool for extracting and converting Super Smash Bros. Melee character models and animations from ISO files into Blender-compatible formats.

## Prerequisites

Before using this tool, you need to have the following software installed:

- **Blender** - Required for processing and exporting 3D models
- **Python** - Required for running various processing scripts

## How It Works

This tool automates the extraction and conversion process through three main stages:

### 1. ISO Export (`iso-export`)
- Uses **mexTool** - https://github.com/akaneia/mexTool
- Extracts `.dat` files from the Melee ISO

### 2. HSD Export (`hsd-export`) 
- Uses **HSDLib** - https://github.com/Ploaj/HSDLib
- Extracts `.smd` and `.dae` model files from `.dat` files
- Extracts `.anim` animation files from `.dat` files

### 3. Final Export (`final-export`)
- Merges `.smd` and `.dae` files into a single `.blend` file
- Imports animation files into the Blender project
- Exports the project to `.glb` format (works well with Godot and other engines)

## Usage

### Basic Usage
Simply drag your Melee ISO file onto `DRAG_ISO_HERE.bat` and the tool will automatically process all characters.

### Command Line Options

```bash
# Process only a single character (see dat_file_mappings.json for valid character names)
./DRAG_ISO_HERE.bat ./path/to/iso --character Mario

# Export only Blender files (skip GLB output)
./DRAG_ISO_HERE.bat ./path/to/iso --blend-only

# Skip animation extraction (models only)
./DRAG_ISO_HERE.bat ./path/to/iso --skip-animations

# Skip model extraction (animations only)
./DRAG_ISO_HERE.bat ./path/to/iso --skip-models
```

## Output

Your final exported files will be located in:
```
final-export/exported/
```

Each character will have:
- A `.blend` file (Blender project)
- A `.glb` file (if not using `--blend-only` option)

## Character Scripts

Individual character export scripts are available in the `CHARACTER_SCRIPTS/` folder for processing specific characters without going through the full pipeline. 
