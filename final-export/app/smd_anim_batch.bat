@echo off
setlocal EnableDelayedExpansion

REM Maya Animation Batch Processor (SMD Direct)
REM ==========================================
REM This script takes an .smd file, a .dae file for mesh replacement (with textures), and animation folder, creates a .blend file
REM with all animations as NLA tracks. It can also export to various glTF formats.
REM
REM Usage: smd_anim_batch.bat "character.smd" "character.dae" "animations_folder" [output.blend] [--gltf|--glb|--gltf-embedded]
REM
REM Export Options:
REM   --gltf           Export to glTF format (separate JSON + BIN files)
REM   --gltf-embedded  Export to glTF format with all data embedded in a single JSON file
REM   --glb            Export to GLB format (single binary file)

echo Maya Animation Batch Processor (SMD Direct)
echo ==========================================

REM Check arguments
if "%~1"=="" (
    echo Error: SMD file path is required
    echo Usage: smd_anim_batch.bat "character.smd" "character.dae" "animations_folder" [output.blend] [--gltf^|--glb^|--gltf-embedded]
    echo.
    echo Examples:
    echo   smd_anim_batch.bat "models\character.smd" "models\character.dae" "animations"
    echo   smd_anim_batch.bat "character.smd" "character.dae" "anims" "character_complete.blend"
    echo   smd_anim_batch.bat "character.smd" "character.dae" "anims" --gltf
    echo   smd_anim_batch.bat "character.smd" "character.dae" "anims" --glb
    echo   smd_anim_batch.bat "character.smd" "character.dae" "anims" --gltf-embedded
    echo   smd_anim_batch.bat "character.smd" "character.dae" "anims" "character_complete.blend" --gltf
    pause
    exit /b 1
)

if "%~2"=="" (
    echo Error: DAE file path is required
    echo Usage: smd_anim_batch.bat "character.smd" "character.dae" "animations_folder" [output.blend] [--gltf^|--glb^|--gltf-embedded]
    pause
    exit /b 1
)

if "%~3"=="" (
    echo Error: Animation folder path is required
    echo Usage: smd_anim_batch.bat "character.smd" "character.dae" "animations_folder" [output.blend] [--gltf^|--glb^|--gltf-embedded]
    pause
    exit /b 1
)

REM Set input paths
set "SMD_FILE=%~1"
set "DAE_FILE=%~2"
set "ANIM_FOLDER=%~3"
set "OUTPUT_FILE=%~4"
set "EXPORT_FLAG="

REM Check for export flags and adjust paths accordingly
if "%~1"=="--gltf" (
    set "EXPORT_FLAG=--gltf"
    set "SMD_FILE=%~2"
    set "DAE_FILE=%~3"
    set "ANIM_FOLDER=%~4"
    set "OUTPUT_FILE=%~5"
) else if "%~2"=="--gltf" (
    set "EXPORT_FLAG=--gltf"
    set "DAE_FILE=%~3"
    set "ANIM_FOLDER=%~4"
    set "OUTPUT_FILE=%~5"
) else if "%~3"=="--gltf" (
    set "EXPORT_FLAG=--gltf"
    set "ANIM_FOLDER=%~4"
    set "OUTPUT_FILE=%~5"
) else if "%~4"=="--gltf" (
    set "EXPORT_FLAG=--gltf"
    set "OUTPUT_FILE=%~5"
) else if "%~5"=="--gltf" (
    set "EXPORT_FLAG=--gltf"
)

if "%~1"=="--glb" (
    set "EXPORT_FLAG=--glb"
    set "SMD_FILE=%~2"
    set "DAE_FILE=%~3"
    set "ANIM_FOLDER=%~4"
    set "OUTPUT_FILE=%~5"
) else if "%~2"=="--glb" (
    set "EXPORT_FLAG=--glb"
    set "DAE_FILE=%~3"
    set "ANIM_FOLDER=%~4"
    set "OUTPUT_FILE=%~5"
) else if "%~3"=="--glb" (
    set "EXPORT_FLAG=--glb"
    set "ANIM_FOLDER=%~4"
    set "OUTPUT_FILE=%~5"
) else if "%~4"=="--glb" (
    set "EXPORT_FLAG=--glb"
    set "OUTPUT_FILE=%~5"
) else if "%~5"=="--glb" (
    set "EXPORT_FLAG=--glb"
)

if "%~1"=="--gltf-embedded" (
    set "EXPORT_FLAG=--gltf-embedded"
    set "SMD_FILE=%~2"
    set "DAE_FILE=%~3"
    set "ANIM_FOLDER=%~4"
    set "OUTPUT_FILE=%~5"
) else if "%~2"=="--gltf-embedded" (
    set "EXPORT_FLAG=--gltf-embedded"
    set "DAE_FILE=%~3"
    set "ANIM_FOLDER=%~4"
    set "OUTPUT_FILE=%~5"
) else if "%~3"=="--gltf-embedded" (
    set "EXPORT_FLAG=--gltf-embedded"
    set "ANIM_FOLDER=%~4"
    set "OUTPUT_FILE=%~5"
) else if "%~4"=="--gltf-embedded" (
    set "EXPORT_FLAG=--gltf-embedded"
    set "OUTPUT_FILE=%~5"
) else if "%~5"=="--gltf-embedded" (
    set "EXPORT_FLAG=--gltf-embedded"
)

REM Validate input files
if not exist "%SMD_FILE%" (
    echo Error: SMD file not found: %SMD_FILE%
    pause
    exit /b 1
)

if not exist "%DAE_FILE%" (
    echo Error: DAE file not found: %DAE_FILE%
    pause
    exit /b 1
)

if not exist "%ANIM_FOLDER%" (
    echo Error: Animation folder not found: %ANIM_FOLDER%
    pause
    exit /b 1
)

REM Check file extension
for %%F in ("%SMD_FILE%") do set "FILE_EXT=%%~xF"
if /i not "%FILE_EXT%"==".smd" (
    echo Error: First parameter must be a .smd file, got: %FILE_EXT%
    pause
    exit /b 1
)

REM Generate output filename if not provided
if "%OUTPUT_FILE%"=="" (
    for %%F in ("%SMD_FILE%") do set "BASE_NAME=%%~nF"
    set "OUTPUT_FILE=!BASE_NAME!_animated.blend"
)

echo.
echo Input SMD file: %SMD_FILE%
echo Input DAE file: %DAE_FILE%
echo Animation folder: %ANIM_FOLDER%
echo Output file: %OUTPUT_FILE%
echo.

REM Find Blender executable
set "BLENDER_CMD="

REM Try common Blender installation paths
if exist "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe" (
    set "BLENDER_CMD=C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"
) else if exist "C:\Program Files\Blender Foundation\Blender 4.1\blender.exe" (
    set "BLENDER_CMD=C:\Program Files\Blender Foundation\Blender 4.1\blender.exe"
) else if exist "C:\Program Files\Blender Foundation\Blender 4.0\blender.exe" (
    set "BLENDER_CMD=C:\Program Files\Blender Foundation\Blender 4.0\blender.exe"
) else if exist "C:\Program Files\Blender Foundation\Blender 3.6\blender.exe" (
    set "BLENDER_CMD=C:\Program Files\Blender Foundation\Blender 3.6\blender.exe"
) else if exist "C:\Program Files\Blender Foundation\Blender\blender.exe" (
    set "BLENDER_CMD=C:\Program Files\Blender Foundation\Blender\blender.exe"
)

REM Try to find blender in PATH
if "%BLENDER_CMD%"=="" (
    where blender.exe >nul 2>&1
    if !errorlevel!==0 (
        set "BLENDER_CMD=blender.exe"
    )
)

REM Try Steam installation
if "%BLENDER_CMD%"=="" (
    if exist "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" (
        set "BLENDER_CMD=C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
    )
)

if "%BLENDER_CMD%"=="" (
    echo Error: Blender not found!
    echo Please install Blender or add it to your PATH
    echo Expected locations:
    echo   - C:\Program Files\Blender Foundation\Blender\blender.exe
    echo   - In your system PATH
    pause
    exit /b 1
)

echo Found Blender: %BLENDER_CMD%
echo.

REM Check for required Python scripts
if not exist "maya_anim_batch_importer.py" (
    echo Error: maya_anim_batch_importer.py not found in current directory
    pause
    exit /b 1
)

if not exist "anim_converter.py" (
    echo Error: anim_converter.py not found in current directory
    pause
    exit /b 1
)

if not exist "smd_to_blend_cli.py" (
    echo Error: smd_to_blend_cli.py not found in current directory
    pause
    exit /b 1
)

echo All required scripts found!
echo.

REM Count animation files
set "ANIM_COUNT=0"
for %%F in ("%ANIM_FOLDER%\*.anim") do (
    set /a ANIM_COUNT+=1
)

if %ANIM_COUNT%==0 (
    echo Error: No .anim files found in %ANIM_FOLDER%
    pause
    exit /b 1
)

echo Found %ANIM_COUNT% animation files in %ANIM_FOLDER%
echo.

REM Batch import animations with SMD and DAE mesh replacement
echo ===== BATCH IMPORTING ANIMATIONS WITH SMD AND DAE MESH REPLACEMENT =====
echo Command: "%BLENDER_CMD%" --background --python maya_anim_batch_importer.py -- "%SMD_FILE%" "%DAE_FILE%" "%ANIM_FOLDER%" "%OUTPUT_FILE%" %EXPORT_FLAG%
echo.

REM Retry logic for Blender crashes
set "MAX_RETRIES=3"
set "RETRY_COUNT=0"

:retry_blender
set /a RETRY_COUNT+=1

if %RETRY_COUNT% gtr 1 (
    echo.
    echo ⚠️  RETRY ATTEMPT %RETRY_COUNT%/%MAX_RETRIES%
    echo Previous attempt failed, retrying Blender import...
    echo.
    
    REM Clean up any partial output file from failed attempt
    if exist "%OUTPUT_FILE%" (
        echo Removing partial output file from failed attempt...
        del "%OUTPUT_FILE%" 2>nul
    )
)

echo Running Blender (Attempt %RETRY_COUNT%/%MAX_RETRIES%)...
"%BLENDER_CMD%" --background --python maya_anim_batch_importer.py -- "%SMD_FILE%" "%DAE_FILE%" "%ANIM_FOLDER%" "%OUTPUT_FILE%" %EXPORT_FLAG%

REM Check if output file was created (more reliable than exit code)
if not exist "%OUTPUT_FILE%" (
    echo.
    echo ❌ ERROR: Output .blend file was not created on attempt %RETRY_COUNT%!
    
    if %RETRY_COUNT% lss %MAX_RETRIES% (
        echo Blender may have crashed with EXCEPTION_ACCESS_VIOLATION or similar error.
        echo Retrying in 2 seconds...
        timeout /t 2 >nul
        goto retry_blender
    ) else (
        echo.
        echo ❌ FINAL ERROR: Failed after %MAX_RETRIES% attempts!
        echo The animation batch import has failed permanently.
        echo This may be due to:
        echo - Corrupted DAE/SMD files
        echo - Memory issues with large models
        echo - Blender version compatibility issues
        echo.
        pause
        exit /b 1
    )
) else (
    if %RETRY_COUNT% gtr 1 (
        echo.
        echo ✅ SUCCESS: Blender import succeeded on attempt %RETRY_COUNT%!
    )
)

echo.
echo ✅ SUCCESS: Animations imported and NLA setup complete
echo.

echo.
echo 🎉 BATCH PROCESSING COMPLETE! 🎉
echo ================================
echo.
echo Input SMD: %SMD_FILE%
echo Input DAE: %DAE_FILE%
echo Animation folder: %ANIM_FOLDER% (%ANIM_COUNT% animations)
echo Output file: %OUTPUT_FILE%
echo.

REM Ask if user wants to open the result (skip when running in batch mode)
if "%~6"=="--batch" (
    echo Skipping Blender open prompt since running in batch mode...
) else (
    set /p "OPEN_RESULT=Would you like to open the result in Blender? (y/n): "
    if /i "%OPEN_RESULT%"=="y" (
        echo Opening %OUTPUT_FILE% in Blender...
        start "" "%BLENDER_CMD%" "%OUTPUT_FILE%"
    ) else (
        echo.
        echo You can open %OUTPUT_FILE% in Blender manually when ready.
    )
)

echo.
echo Process completed successfully!
if not "%~6"=="--batch" pause