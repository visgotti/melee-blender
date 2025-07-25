@echo off
REM Blend DAE Mesh Replacer Batch Script
REM This script runs the blend_dae_mesh_replacer.py script with Blender
REM 
REM Usage: blend_dae_mesh_replacer.bat input.blend mesh.dae output.blend
REM Example: blend_dae_mesh_replacer.bat marth_animated.blend marth_new.dae marth_final.blend

setlocal enabledelayedexpansion

REM Check if correct number of arguments provided
if "%~3"=="" (
    echo Error: Insufficient arguments
    echo Usage: %~nx0 input.blend mesh.dae output.blend
    echo Example: %~nx0 marth_animated.blend marth_new.dae marth_final.blend
    pause
    exit /b 1
)

REM Get script arguments
set "BLEND_FILE=%~1"
set "DAE_FILE=%~2"
set "OUTPUT_FILE=%~3"

REM Check if input files exist
if not exist "%BLEND_FILE%" (
    echo Error: Blend file '%BLEND_FILE%' not found
    pause
    exit /b 1
)

if not exist "%DAE_FILE%" (
    echo Error: DAE file '%DAE_FILE%' not found
    pause
    exit /b 1
)

REM Find Blender executable
set "BLENDER_EXE="

REM Common Blender installation paths
set "BLENDER_PATHS[0]=C:\Program Files\Blender Foundation\Blender 4.0\blender.exe"
set "BLENDER_PATHS[1]=C:\Program Files\Blender Foundation\Blender 4.1\blender.exe"
set "BLENDER_PATHS[2]=C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"
set "BLENDER_PATHS[3]=C:\Program Files\Blender Foundation\Blender 3.6\blender.exe"
set "BLENDER_PATHS[4]=C:\Program Files\Blender Foundation\Blender 3.5\blender.exe"
set "BLENDER_PATHS[5]=C:\Program Files\Blender Foundation\Blender 3.4\blender.exe"
set "BLENDER_PATHS[6]=C:\Program Files (x86)\Blender Foundation\Blender 4.0\blender.exe"
set "BLENDER_PATHS[7]=C:\Program Files (x86)\Blender Foundation\Blender 4.1\blender.exe"
set "BLENDER_PATHS[8]=C:\Program Files (x86)\Blender Foundation\Blender 4.2\blender.exe"

REM Check each path
for /L %%i in (0,1,8) do (
    if exist "!BLENDER_PATHS[%%i]!" (
        set "BLENDER_EXE=!BLENDER_PATHS[%%i]!"
        goto :found_blender
    )
)

REM Check if blender is in PATH
where blender.exe >nul 2>&1
if %errorlevel%==0 (
    set "BLENDER_EXE=blender.exe"
    goto :found_blender
)

REM Blender not found
echo Error: Blender executable not found
echo Please ensure Blender is installed or add it to your PATH
echo Common installation paths checked:
for /L %%i in (0,1,8) do (
    echo   - !BLENDER_PATHS[%%i]!
)
pause
exit /b 1

:found_blender
echo Found Blender: %BLENDER_EXE%
echo.

REM Get the directory of this batch file (where the Python script should be)
set "SCRIPT_DIR=%~dp0"
set "PYTHON_SCRIPT=%SCRIPT_DIR%blend_dae_mesh_replacer.py"

REM Check if Python script exists
if not exist "%PYTHON_SCRIPT%" (
    echo Error: Python script not found: %PYTHON_SCRIPT%
    echo Make sure blend_dae_mesh_replacer.py is in the same directory as this batch file
    pause
    exit /b 1
)

echo ===========================================
echo BLEND DAE MESH REPLACER
echo ===========================================
echo Input .blend file: %BLEND_FILE%
echo Input .dae file:   %DAE_FILE%
echo Output .blend file: %OUTPUT_FILE%
echo Python script:     %PYTHON_SCRIPT%
echo ===========================================
echo.

REM Run Blender with the script
echo Running Blender...

REM Retry logic for Blender crashes
set "MAX_RETRIES=3"
set "RETRY_COUNT=0"

:retry_blender_mesh
set /a RETRY_COUNT+=1

if %RETRY_COUNT% gtr 1 (
    echo.
    echo ⚠️  RETRY ATTEMPT %RETRY_COUNT%/%MAX_RETRIES%
    echo Previous attempt failed, retrying Blender mesh replacement...
    echo.
    
    REM Clean up any partial output file from failed attempt
    if exist "%OUTPUT_FILE%" (
        echo Removing partial output file from failed attempt...
        del "%OUTPUT_FILE%" 2>nul
    )
)

echo Running Blender (Attempt %RETRY_COUNT%/%MAX_RETRIES%)...
"%BLENDER_EXE%" --background --python "%PYTHON_SCRIPT%" -- "%BLEND_FILE%" "%DAE_FILE%" "%OUTPUT_FILE%"

REM Check if the command was successful
if %errorlevel%==0 (
    if %RETRY_COUNT% gtr 1 (
        echo.
        echo ✅ SUCCESS: Blender mesh replacement succeeded on attempt %RETRY_COUNT%!
    )
) else (
    echo.
    echo ❌ ERROR: Mesh replacement failed on attempt %RETRY_COUNT%!
    
    if %RETRY_COUNT% lss %MAX_RETRIES% (
        echo Blender may have crashed with EXCEPTION_ACCESS_VIOLATION or similar error.
        echo Retrying in 2 seconds...
        timeout /t 2 >nul
        goto retry_blender_mesh
    ) else (
        echo.
        echo ❌ FINAL ERROR: Failed after %MAX_RETRIES% attempts!
        echo Mesh replacement has failed permanently.
        echo This may be due to:
        echo - Corrupted DAE/blend files
        echo - Memory issues with large models  
        echo - Blender version compatibility issues
        echo.
        echo ===========================================
        echo ERROR! Mesh replacement failed.
        echo Check the output above for error details.
        echo ===========================================
        pause
        exit /b 1
    )
    )
    echo.
    echo ===========================================
    echo SUCCESS! Mesh replacement completed.
    echo Output file: %OUTPUT_FILE%
    echo ===========================================
) else (echo.
pause
