# Melee Blender Export Tool

Extract character models and animations from Super Smash Bros. Melee ISO to GLB format.

## Quick Start

### Option 1: GUI (Drag & Drop)

| Platform | How to Use |
|----------|------------|
| **macOS** | Double-click `MeleeExtractor.app` or run `./ui.sh` |
| **Windows** | Double-click `MeleeExtractor.exe` or run `ui.bat` |
| **Linux** | Run `./ui.sh` (Python Tkinter GUI) |

### Option 2: Command Line

| Platform | Script | Example |
|----------|--------|---------|
| **macOS/Linux** | `./extract.sh` | `./extract.sh --character Fox --no-blender` |
| **Windows** | `extract.bat` | `extract.bat --character Fox --no-blender` |

The script will auto-find any `.iso` file in the current directory and ask for confirmation.

### CLI Options

| Option | Description |
|--------|-------------|
| `-c, --character NAME` | Only process specified character |
| `--skip-animations` | Skip animation extraction |
| `--skip-models` | Skip model extraction |
| `--blend-only` | Only output .blend files, skip GLB |
| `--no-blender` | Pure Python GLB export (no Blender required) |
| `-f, --force` | Force re-extraction even if files exist |
| `--list-characters` | List all available characters and exit |

## Prerequisites

- **Python 3.8+** with `numpy` and `Pillow`
- **Blender 4.0+** (optional - only needed without `--no-blender` flag)

```bash
# Set up Python environment
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install numpy Pillow
```

## Platform Support (Legacy)

| Platform | Entry Point | Notes |
|----------|-------------|-------|
| **Windows** | `extract.bat` or `MeleeExtractor.exe` | Full support |
| **macOS** | `extract.sh` or `MeleeExtractor.app` | Full support |
| **Linux** | `extract.sh` or `./ui.sh` | Full support |

## How It Works

This tool automates the extraction and conversion process through three main stages:

### 1. ISO Export (`iso-export`)
- **Windows**: Uses **mexTool** - https://github.com/akaneia/mexTool
- **macOS/Linux**: Uses built-in Python ISO extractor (`cross-platform/iso_extractor.py`)
- Extracts `.dat` files from the Melee ISO

### 2. HSD Export (`hsd-export`) 
- **Windows**: Uses **HSDLib** - https://github.com/Ploaj/HSDLib
- **macOS/Linux**: Uses built-in Python HSD parser (`cross-platform/hsd_exporter.py`)
- Extracts `.smd` and `.dae` model files from `.dat` files
- Extracts `.anim` animation files from `.dat` files

### 3. Final Export (`final-export`)
- Merges `.smd` and `.dae` files into a single `.blend` file
- Imports animation files into the Blender project
- Exports the project to `.glb` format (works well with Godot and other engines)

## Usage

### macOS / Linux

```bash
# Make the script executable (first time only)
chmod +x DRAG_ISO_HERE.sh

# Basic usage - process all characters
./DRAG_ISO_HERE.sh /path/to/melee.iso

# Process only a single character
./DRAG_ISO_HERE.sh melee.iso --character Mario

# Export only Blender files (skip GLB output)
./DRAG_ISO_HERE.sh melee.iso --blend-only

# Skip animation extraction (models only)
./DRAG_ISO_HERE.sh melee.iso --skip-animations

# List all available characters
./DRAG_ISO_HERE.sh --list-characters
```

### Windows

```bash
# Basic usage - drag ISO onto DRAG_ISO_HERE.bat, or:
DRAG_ISO_HERE.bat path\to\melee.iso

# Process only a single character
DRAG_ISO_HERE.bat path\to\iso --character Mario

# Export only Blender files (skip GLB output)
DRAG_ISO_HERE.bat path\to\iso --blend-only

# Skip animation extraction (models only)
DRAG_ISO_HERE.bat path\to\iso --skip-animations

# Skip model extraction (animations only)
DRAG_ISO_HERE.bat path\to\iso --skip-models
```

## Output

Your final exported files will be located in:
```
final-export/exported/
```

Each character will have:
- A `.blend` file (Blender project)
- A `.glb` file (if not using `--blend-only` option)

## Environment Variables

| Variable | Description |
|----------|-------------|
| `BLENDER_PATH` | Path to Blender executable (auto-detected if not set) |

## Cross-Platform Implementation

The `cross-platform/` directory contains a pure Python implementation of the export pipeline:

- **iso_extractor.py** - GameCube ISO file extraction
- **hsd_exporter.py** - HSD .dat file parsing and model/animation export
- **melee_exporter.py** - Main pipeline orchestrator

See [cross-platform/README.md](cross-platform/README.md) for technical details.

