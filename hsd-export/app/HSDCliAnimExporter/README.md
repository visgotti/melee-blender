# HSDCliAnimExporter

This tool extracts animations from Super Smash Bros. Melee AJ.dat and base .dat files.

## Usage

```
HSDCliAnimExporter.exe <input_file.dat> <output_directory> [options]
```

### Parameters

- `input_file.dat`: Path to the input .dat file (AJ.dat or base .dat)
- `output_directory`: Directory where animations will be exported

### Options

- `--json`: Also export animations in JSON format with additional details
- `--verbose`: Display detailed information during processing

### Examples

```
HSDCliAnimExporter.exe "PlCaAJ.dat" "output\captain"
HSDCliAnimExporter.exe "PlFxNr.dat" "output\fox" --json
```

## Using the Batch File

For convenience, you can use the provided batch file:

```
run_extract_animations.bat <input_file> <output_dir>
```

Example:
```
run_extract_animations.bat "test\marth\raw\PlMsAJ.dat" "test\marth\animations"
```

## What's Exported

- **DAT Files**: Raw animation data for each animation in the input file
- **JSON Files** (when using `--json`): Metadata about each animation including:
  - Frame count
  - Joint nodes with their tracks
  - Track types and properties

## About Animation Files

Melee uses several types of animation files:
- **AJ.dat files**: Contain most fighter animations (attacks, movement, etc.)
- **Base .dat files**: May contain additional animations
- **DViWaitAJ.dat files**: Contain victory animations

The exported files can be imported into the HSDRawViewer tool for further viewing or editing.
