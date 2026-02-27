@echo off
setlocal EnableDelayedExpansion

REM Melee Blender Extract Script - Windows Batch Version
REM Extracts character models and animations from Super Smash Bros. Melee ISO

set "SCRIPT_DIR=%~dp0"
set "PYTHON_SCRIPT=%SCRIPT_DIR%cross-platform\melee_exporter.py"

echo.
echo =============================================
echo    MELEE BLENDER EXTRACT TOOL
echo =============================================
echo.

REM Find Python
set "PYTHON="

REM Check for venv first
if exist "%SCRIPT_DIR%.venv\Scripts\python.exe" (
    set "PYTHON=%SCRIPT_DIR%.venv\Scripts\python.exe"
    goto :found_python
)

REM Check for python3
where python3 >nul 2>&1
if %errorlevel% equ 0 (
    set "PYTHON=python3"
    goto :found_python
)

REM Check for python
where python >nul 2>&1
if %errorlevel% equ 0 (
    set "PYTHON=python"
    goto :found_python
)

echo ERROR: Python not found!
echo Please install Python 3.8 or later.
pause
exit /b 1

:found_python
echo Using Python: %PYTHON%

REM Check if exporter script exists
if not exist "%PYTHON_SCRIPT%" (
    echo ERROR: melee_exporter.py not found at %PYTHON_SCRIPT%
    pause
    exit /b 1
)

REM Parse arguments
set "ISO_PATH="
set "EXTRA_ARGS="
set "SHOW_HELP=0"
set "LIST_CHARS=0"

:parse_args
if "%~1"=="" goto :done_parsing

if /i "%~1"=="-h" (
    set "SHOW_HELP=1"
    shift
    goto :parse_args
)
if /i "%~1"=="--help" (
    set "SHOW_HELP=1"
    shift
    goto :parse_args
)
if /i "%~1"=="-c" (
    set "EXTRA_ARGS=!EXTRA_ARGS! --character %~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--character" (
    set "EXTRA_ARGS=!EXTRA_ARGS! --character %~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--skip-animations" (
    set "EXTRA_ARGS=!EXTRA_ARGS! --skip-animations"
    shift
    goto :parse_args
)
if /i "%~1"=="--skip-models" (
    set "EXTRA_ARGS=!EXTRA_ARGS! --skip-models"
    shift
    goto :parse_args
)
if /i "%~1"=="--blend-only" (
    set "EXTRA_ARGS=!EXTRA_ARGS! --blend-only"
    shift
    goto :parse_args
)
if /i "%~1"=="--no-blender" (
    set "EXTRA_ARGS=!EXTRA_ARGS! --no-blender"
    shift
    goto :parse_args
)
if /i "%~1"=="-f" (
    set "EXTRA_ARGS=!EXTRA_ARGS! --force"
    shift
    goto :parse_args
)
if /i "%~1"=="--force" (
    set "EXTRA_ARGS=!EXTRA_ARGS! --force"
    shift
    goto :parse_args
)
if /i "%~1"=="--list-characters" (
    set "LIST_CHARS=1"
    set "EXTRA_ARGS=!EXTRA_ARGS! --list-characters"
    shift
    goto :parse_args
)

REM Check if argument is an ISO file
echo %~1 | findstr /i "\.iso$" >nul
if %errorlevel% equ 0 (
    set "ISO_PATH=%~1"
    shift
    goto :parse_args
)

REM Unknown arg, pass through
set "EXTRA_ARGS=!EXTRA_ARGS! %~1"
shift
goto :parse_args

:done_parsing

if %SHOW_HELP% equ 1 (
    echo Usage: extract.bat [ISO_PATH] [OPTIONS]
    echo.
    echo If no ISO path provided, will search for .iso files in current directory.
    echo.
    echo Options:
    echo   -c, --character NAME    Only process specified character
    echo   --skip-animations       Skip animation extraction
    echo   --skip-models           Skip model extraction
    echo   --blend-only            Only output .blend files, skip GLB
    echo   --no-blender            Use pure Python GLB export (no Blender required)
    echo   -f, --force             Force re-extraction even if files exist
    echo   --list-characters       List all available characters and exit
    echo   -h, --help              Show this help message
    echo.
    pause
    exit /b 0
)

REM If --list-characters was passed, run without ISO
if %LIST_CHARS% equ 1 (
    "%PYTHON%" "%PYTHON_SCRIPT%" --list-characters
    pause
    exit /b 0
)

REM Find or validate ISO
if "%ISO_PATH%"=="" (
    echo Searching for ISO files in current directory...
    echo.
    
    REM Search for ISO in current directory
    for %%f in (*.iso *.ISO) do (
        set "ISO_PATH=%%f"
        goto :found_iso
    )
    
    REM Search in script directory
    for %%f in ("%SCRIPT_DIR%*.iso" "%SCRIPT_DIR%*.ISO") do (
        set "ISO_PATH=%%f"
        goto :found_iso
    )
    
    echo ERROR: No .iso file found in current directory or script directory.
    echo.
    echo Please either:
    echo   1. Provide the ISO path as an argument: extract.bat path\to\melee.iso
    echo   2. Place the Melee ISO in this directory and run: extract.bat
    echo   3. Drag and drop the ISO onto extract.bat
    echo.
    pause
    exit /b 1
)

:found_iso
if "%ISO_PATH%"=="" (
    echo ERROR: No ISO file found.
    pause
    exit /b 1
)

REM Confirm with user (only if we auto-found it)
if "%~1"=="" (
    echo Found ISO: %ISO_PATH%
    echo.
    set /p "CONFIRM=Is this the correct Melee ISO? (Y/n): "
    if /i "!CONFIRM!"=="n" (
        echo.
        echo Please provide the correct ISO path: extract.bat path\to\melee.iso
        pause
        exit /b 1
    )
    if /i "!CONFIRM!"=="no" (
        echo.
        echo Please provide the correct ISO path: extract.bat path\to\melee.iso
        pause
        exit /b 1
    )
)

REM Check if ISO exists
if not exist "%ISO_PATH%" (
    echo ERROR: ISO file not found: %ISO_PATH%
    pause
    exit /b 1
)

echo.
echo Using ISO: %ISO_PATH%
echo.

REM Run the exporter
"%PYTHON%" "%PYTHON_SCRIPT%" "%ISO_PATH%" %EXTRA_ARGS%

if %errorlevel% equ 0 (
    echo.
    echo =============================================
    echo    EXTRACTION COMPLETE!
    echo =============================================
) else (
    echo.
    echo Extraction failed with exit code: %errorlevel%
)

pause
exit /b %errorlevel%
