#!/bin/bash
#
# Melee Blender Export Tool - macOS/Linux Entry Point
#
# A cross-platform tool for extracting character models and animations
# from Super Smash Bros. Melee ISO files and exporting them as GLB files.
#
# Usage:
#   ./DRAG_ISO_HERE.sh /path/to/melee.iso
#   ./DRAG_ISO_HERE.sh /path/to/melee.iso --character Mario
#   ./DRAG_ISO_HERE.sh /path/to/melee.iso --skip-animations
#   ./DRAG_ISO_HERE.sh /path/to/melee.iso --blend-only
#
# Or drag an ISO file onto this script in Finder (macOS)
#

set -e  # Exit on error

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CROSS_PLATFORM_DIR="${SCRIPT_DIR}/cross-platform"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

print_header() {
    echo -e "${BLUE}============================================================${NC}"
    echo -e "${BLUE}  MELEE BLENDER EXPORT TOOL - Cross-Platform${NC}"
    echo -e "${BLUE}============================================================${NC}"
    echo ""
}

print_error() {
    echo -e "${RED}ERROR: $1${NC}" >&2
}

print_warning() {
    echo -e "${YELLOW}WARNING: $1${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_info() {
    echo -e "${CYAN}$1${NC}"
}

# Check if Python 3 is available
check_python() {
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    elif command -v python &> /dev/null; then
        # Check if 'python' is Python 3
        if python --version 2>&1 | grep -q "Python 3"; then
            PYTHON_CMD="python"
        else
            print_error "Python 3 is required but not found."
            print_info "Please install Python 3: https://www.python.org/downloads/"
            exit 1
        fi
    else
        print_error "Python 3 is required but not found."
        print_info "Please install Python 3: https://www.python.org/downloads/"
        exit 1
    fi
    
    print_success "Found Python: $(${PYTHON_CMD} --version)"
}

# Check if Blender is available
check_blender() {
    # Check environment variable first
    if [ -n "${BLENDER_PATH}" ] && [ -x "${BLENDER_PATH}" ]; then
        print_success "Found Blender (from BLENDER_PATH): ${BLENDER_PATH}"
        return 0
    fi
    
    # Check common macOS paths
    local blender_paths=(
        "/Applications/Blender.app/Contents/MacOS/Blender"
        "/Applications/Blender.app/Contents/MacOS/blender"
        "$HOME/Applications/Blender.app/Contents/MacOS/Blender"
        "/Applications/Blender 4.2.app/Contents/MacOS/Blender"
        "/Applications/Blender 4.1.app/Contents/MacOS/Blender"
        "/Applications/Blender 4.0.app/Contents/MacOS/Blender"
        "/Applications/Blender 3.6.app/Contents/MacOS/Blender"
    )
    
    for path in "${blender_paths[@]}"; do
        if [ -x "$path" ]; then
            export BLENDER_PATH="$path"
            print_success "Found Blender: $path"
            return 0
        fi
    done
    
    # Check PATH
    if command -v blender &> /dev/null; then
        export BLENDER_PATH=$(command -v blender)
        print_success "Found Blender in PATH: ${BLENDER_PATH}"
        return 0
    fi
    
    print_error "Blender not found!"
    print_info "Please install Blender from https://www.blender.org/download/"
    print_info "Or set the BLENDER_PATH environment variable."
    exit 1
}

# Show usage
show_usage() {
    echo "Usage: $0 [OPTIONS] <path_to_iso>"
    echo ""
    echo "Options:"
    echo "  --character NAME     Process only the specified character"
    echo "  --skip-animations    Skip animation extraction"
    echo "  --skip-models        Skip model extraction"
    echo "  --blend-only         Only output .blend files, skip GLB"
    echo "  --no-blender         Use pure Python GLB export (no Blender required)"
    echo "  --force              Force re-extraction even if files exist"
    echo "  --list-characters    List all available characters"
    echo "  --help               Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 /path/to/melee.iso"
    echo "  $0 melee.iso --character Mario"
    echo "  $0 melee.iso --skip-animations --blend-only"
    echo "  $0 melee.iso --character Fox --no-blender"
    echo ""
}

# Main function
main() {
    print_header
    
    # Parse arguments
    ISO_PATH=""
    EXTRA_ARGS=()
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --help|-h)
                show_usage
                exit 0
                ;;
            --character|-c)
                EXTRA_ARGS+=("--character" "$2")
                shift 2
                ;;
            --skip-animations)
                EXTRA_ARGS+=("--skip-animations")
                shift
                ;;
            --skip-models)
                EXTRA_ARGS+=("--skip-models")
                shift
                ;;
            --blend-only)
                EXTRA_ARGS+=("--blend-only")
                shift
                ;;
            --no-blender)
                EXTRA_ARGS+=("--no-blender")
                shift
                ;;
            --force|-f)
                EXTRA_ARGS+=("--force")
                shift
                ;;
            --list-characters)
                EXTRA_ARGS+=("--list-characters")
                # Create a dummy ISO path for list mode
                ISO_PATH="dummy"
                shift
                ;;
            -*)
                print_error "Unknown option: $1"
                show_usage
                exit 1
                ;;
            *)
                if [ -z "$ISO_PATH" ]; then
                    ISO_PATH="$1"
                else
                    print_error "Unexpected argument: $1"
                    show_usage
                    exit 1
                fi
                shift
                ;;
        esac
    done
    
    # Check if ISO path was provided
    if [ -z "$ISO_PATH" ]; then
        print_error "No ISO file provided."
        echo ""
        show_usage
        exit 1
    fi
    
    # Handle list-characters mode
    if [[ " ${EXTRA_ARGS[*]} " =~ " --list-characters " ]]; then
        check_python
        cd "$CROSS_PLATFORM_DIR"
        ${PYTHON_CMD} melee_exporter.py dummy --list-characters
        exit $?
    fi
    
    # Check if ISO file exists
    if [ ! -f "$ISO_PATH" ]; then
        print_error "ISO file not found: $ISO_PATH"
        exit 1
    fi
    
    # Check file extension
    if [[ ! "$ISO_PATH" =~ \.iso$ ]] && [[ ! "$ISO_PATH" =~ \.ISO$ ]]; then
        print_error "File does not appear to be an ISO: $ISO_PATH"
        exit 1
    fi
    
    # Get absolute path
    ISO_PATH=$(cd "$(dirname "$ISO_PATH")" && pwd)/$(basename "$ISO_PATH")
    
    print_info "ISO Path: $ISO_PATH"
    print_info "Script Directory: $SCRIPT_DIR"
    echo ""
    
    # Check dependencies
    print_info "Checking dependencies..."
    check_python
    check_blender
    echo ""
    
    # Run the Python exporter
    print_info "Starting export pipeline..."
    echo ""
    
    cd "$CROSS_PLATFORM_DIR"
    ${PYTHON_CMD} melee_exporter.py "$ISO_PATH" "${EXTRA_ARGS[@]}"
    
    exit_code=$?
    
    if [ $exit_code -eq 0 ]; then
        echo ""
        print_success "Export complete!"
        print_info "Output files are in: ${SCRIPT_DIR}/final-export/exported/"
    else
        echo ""
        print_error "Export failed with exit code: $exit_code"
    fi
    
    exit $exit_code
}

# Run main function with all arguments
main "$@"
