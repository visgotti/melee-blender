import json
import os
import shutil
from pathlib import Path

from iso_extractor import ISOExtractor
from hsd_exporter_11 import HSDExporter


def _load_character_map(map_path: str) -> dict:
    with open(map_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {entry["character"]: entry for entry in data}


def extract_character(iso_path: str, character: str, options_json: str, work_dir: str = "/work") -> bytes:
    """
    Extract a character model from a Melee ISO and return GLB bytes.
    This keeps the core Python logic intact and runs entirely in Pyodide.
    """
    work_dir = Path(work_dir)
    options = json.loads(options_json) if options_json else {}
    skip_animations = bool(options.get("skipAnimations"))
    skip_models = bool(options.get("skipModels"))
    blend_only = bool(options.get("blendOnly"))
    no_blender = bool(options.get("noBlender", True))
    force_extract = bool(options.get("force"))

    if not no_blender:
        raise RuntimeError("Browser mode only supports --no-blender")
    if blend_only:
        raise RuntimeError("Browser mode does not support --blend-only")
    if skip_models:
        raise RuntimeError("Browser mode requires models; disable --skip-models")
    iso_out = work_dir / "iso-export"
    hsd_out = work_dir / "hsd-export" / character / "models"
    iso_out.mkdir(parents=True, exist_ok=True)
    hsd_out.mkdir(parents=True, exist_ok=True)

    if force_extract and iso_out.exists():
        shutil.rmtree(iso_out, ignore_errors=True)

    # Extract full ISO (simple, consistent with CLI logic)
    if not iso_out.exists() or not any(iso_out.iterdir()):
        extractor = ISOExtractor()
        ok = extractor.extract_iso(str(iso_path), str(iso_out), verbose=False)
        if not ok:
            raise RuntimeError("ISO extraction failed")

    # Map character -> base outfit file
    map_path = "/py/dat_file_mappings.json"
    char_map = _load_character_map(map_path)
    if character not in char_map:
        raise ValueError(f"Unknown character: {character}")

    base_file = char_map[character]["baseOutfit"]
    dat_path = iso_out / base_file
    if not dat_path.exists():
        # Some ISOs store data under a files/ or deeper path; search fallback
        matches = list(iso_out.rglob(base_file))
        if not matches:
            raise FileNotFoundError(f"DAT file not found: {base_file}")
        dat_path = matches[0]

    # Export model via HSD exporter
    exporter = HSDExporter()
    ok = exporter.export_model(str(dat_path), character, str(hsd_out))
    if not ok:
        raise RuntimeError("HSD export failed")

    glb_path = hsd_out / f"{character}.glb"
    if not glb_path.exists():
        raise FileNotFoundError(f"GLB not found: {glb_path}")

    return glb_path.read_bytes()


def extract_character_with_debug(iso_path: str, character: str, options_json: str, work_dir: str = "/work") -> dict:
    """
    Extract a character model and return GLB bytes along with debug info (SMD, DAE text).
    """
    work_dir = Path(work_dir)
    options = json.loads(options_json) if options_json else {}
    skip_animations = bool(options.get("skipAnimations"))
    force_extract = bool(options.get("force"))

    iso_out = work_dir / "iso-export"
    hsd_out = work_dir / "hsd-export" / character / "models"
    iso_out.mkdir(parents=True, exist_ok=True)
    hsd_out.mkdir(parents=True, exist_ok=True)

    if force_extract and iso_out.exists():
        shutil.rmtree(iso_out, ignore_errors=True)

    # Extract full ISO
    if not iso_out.exists() or not any(iso_out.iterdir()):
        extractor = ISOExtractor()
        ok = extractor.extract_iso(str(iso_path), str(iso_out), verbose=False)
        if not ok:
            raise RuntimeError("ISO extraction failed")

    # Map character -> base outfit file
    map_path = "/py/dat_file_mappings.json"
    char_map = _load_character_map(map_path)
    if character not in char_map:
        raise ValueError(f"Unknown character: {character}")

    base_file = char_map[character]["baseOutfit"]
    dat_path = iso_out / base_file
    if not dat_path.exists():
        matches = list(iso_out.rglob(base_file))
        if not matches:
            raise FileNotFoundError(f"DAT file not found: {base_file}")
        dat_path = matches[0]

    # Export model via HSD exporter
    exporter = HSDExporter()
    ok = exporter.export_model(str(dat_path), character, str(hsd_out))
    if not ok:
        raise RuntimeError("HSD export failed")

    glb_path = hsd_out / f"{character}.glb"
    smd_path = hsd_out / f"{character}.smd"
    dae_path = hsd_out / f"{character}.dae"
    
    result = {
        "glb": glb_path.read_bytes() if glb_path.exists() else b"",
        "smd": smd_path.read_text() if smd_path.exists() else "",
        "dae": dae_path.read_text() if dae_path.exists() else "",
    }
    
    return result
