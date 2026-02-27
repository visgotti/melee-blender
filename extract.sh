#!/bin/bash
# Melee Blender Extract Script - Cross-Platform Shell Version
# Extracts character models and animations from Super Smash Bros. Melee ISO

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_SCRIPT="$SCRIPT_DIR/cross-platform/melee_exporter.py"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

print_header() {
    echo ""
    echo -e "${CYAN}=============================================${NC}"
    echo -e "${CYAN}   MELEE BLENDER EXTRACT TOOL${NC}"
    echo -e "${CYAN}=============================================${NC}"
    echo ""
}

print_usage() {
    echo "Usage: $0 [ISO_PATH] [OPTIONS]"
    echo ""
    echo "If no ISO path provided, will search for .iso files in current directory."
    echo ""
    echo "Options:"
    echo "  -c, --character NAME    Only process specified character"
    echo "  --skip-animations       Skip animation extraction"
    echo "  --skip-models           Skip model extraction"
    echo "  --blend-only            Only output .blend files, skip GLB"
    echo "  --no-blender            Use pure Python GLB export (no Blender required)"
    echo "  -f, --force             Force re-extraction even if files exist"
    echo "  --list-characters       List all available characters and exit"
    echo "  -h, --help              Show this help message"
    echo ""
}

find_python() {
    # Check for venv first
    if [ -f "$SCRIPT_DIR/.venv/bin/python" ]; then
        echo "$SCRIPT_DIR/.venv/bin/python"
        return
    fi
    
    # Check for python3
    if command -v python3 &> /dev/null; then
        echo "python3"
        return
    fi
    
    # Check for python
    if command -v python &> /dev/null; then
        echo "python"
        return
    fi
    
    echo ""
}

find_iso_in_directory() {
    local dir="$1"
    local iso_files=()
    
    while IFS= read -r -d '' file; do
        iso_files+=("$file")
    done < <(find "$dir" -maxdepth 1 -type f -iname "*.iso" -print0 2>/dev/null)
    
    if [ ${#iso_files[@]} -eq 0 ]; then
        return 1
    fi
    
    # Return first ISO found
    echo "${iso_files[0]}"
}

confirm_iso() {
    local iso_path="$1"
    local iso_name=$(basename "$iso_path")
    
    echo -e "${YELLOW}Found ISO: ${iso_name}${NC}"
    echo ""
    read -p "Is this the correct Melee ISO? (Y/n): " response
    
    case "$response" in
        [nN]|[nN][oO])
            return 1
            ;;
        *)
            return 0
            ;;
    esac
}

# Main script starts here
print_header

# Find Python
PYTHON=$(find_python)
if [ -z "$PYTHON" ]; then
    echo -e "${RED}ERROR: Python not found!${NC}"
    echo "Please install Python 3.8 or later."
    exit 1
fi

echo -e "Using Python: ${GREEN}$PYTHON${NC}"

# Check if exporter script exists
if [ ! -f "$PYTHON_SCRIPT" ]; then
    echo -e "${RED}ERROR: melee_exporter.py not found at $PYTHON_SCRIPT${NC}"
    exit 1
fi

# Parse arguments
ISO_PATH=""
EXTRA_ARGS=()
SHOW_HELP=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            SHOW_HELP=true
            shift
            ;;
        -c|--character)
            EXTRA_ARGS+=("--character" "$2")
            shift 2
            ;;
        --skip-animations|--skip-models|--blend-only|--no-blender|--force|-f|--list-characters)
            EXTRA_ARGS+=("$1")
            shift
            ;;
        *.iso|*.ISO)
            ISO_PATH="$1"
            shift
            ;;
        *)
            # Unknown arg, pass through
            EXTRA_ARGS+=("$1")
            shift
            ;;
    esac
done

if [ "$SHOW_HELP" = true ]; then
    print_usage
    exit 0
fi

# If --list-characters was passed, run without ISO
for arg in "${EXTRA_ARGS[@]}"; do
    if [ "$arg" = "--list-characters" ]; then
        "$PYTHON" "$PYTHON_SCRIPT" --list-characters
        exit 0
    fi
done

# Find or validate ISO
if [ -z "$ISO_PATH" ]; then
    echo "Searching for ISO files in current directory..."
    echo ""
    
    ISO_PATH=$(find_iso_in_directory "$(pwd)")
    
    if [ -z "$ISO_PATH" ]; then
        # Also check script directory
        ISO_PATH=$(find_iso_in_directory "$SCRIPT_DIR")
    fi
    
    if [ -z "$ISO_PATH" ]; then
        echo -e "${RED}ERROR: No .iso file found in current directory or script directory.${NC}"
        echo ""
        echo "Please either:"
        echo "  1. Provide the ISO path as an argument: ./extract.sh path/to/melee.iso"
        echo "  2. Place the Melee ISO in this directory and run: ./extract.sh"
        echo ""
        exit 1
    fi
    
    # Confirm with user
    if ! confirm_iso "$ISO_PATH"; then
        echo ""
        echo "Please provide the correct ISO path: ./extract.sh path/to/melee.iso"
        exit 1
    fi
else
    # Validate provided ISO path
    if [ ! -f "$ISO_PATH" ]; then
        echo -e "${RED}ERROR: ISO file not found: $ISO_PATH${NC}"
        exit 1
    fi
fi

echo ""
echo -e "${GREEN}Using ISO: $ISO_PATH${NC}"
echo ""

# Run the exporter
"$PYTHON" "$PYTHON_SCRIPT" "$ISO_PATH" "${EXTRA_ARGS[@]}"

exit_code=$?
if [ $exit_code -eq 0 ]; then
    echo ""
    echo -e "${GREEN}=============================================${NC}"
    echo -e "${GREEN}   EXTRACTION COMPLETE!${NC}"
    echo -e "${GREEN}=============================================${NC}"
else
    echo ""
    echo -e "${RED}Extraction failed with exit code: $exit_code${NC}"
fi

exit $exit_code
