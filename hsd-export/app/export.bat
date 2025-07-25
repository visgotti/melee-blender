@echo off
REM HSD CLI Exporter Batch Script
REM Usage: export.bat <input.dat> <export_name> [export_directory]
REM Example: export.bat "PlMsNr.dat" "marth" "C:\Output\marth"

if "%~1"=="" (
    echo Usage: export.bat ^<input.dat^> ^<export_name^> [export_directory]
    echo.
    echo Example: export.bat "PlMsNr.dat" "marth" "C:\Output\marth"
    echo.
    echo This will create:
    echo   - [export_directory]\marth.dae
    echo   - [export_directory]\marth.smd
    pause
    exit /b 1
)

if "%~2"=="" (
    echo Error: Missing export name parameter
    echo Usage: export.bat ^<input.dat^> ^<export_name^> [export_directory]
    pause
    exit /b 1
)

set INPUT_FILE=%~1
set EXPORT_NAME=%~2

REM Check if export directory was provided as third parameter
if "%~3"=="" (
    REM Default export directory if none provided
    set EXPORT_DIR=%~dp0..\exported\%EXPORT_NAME%
) else (
    set EXPORT_DIR=%~3
)

set OUTPUT_BASENAME=%EXPORT_DIR%\%EXPORT_NAME%

echo Creating export directory: %EXPORT_DIR%
if not exist "%EXPORT_DIR%" (
    echo Creating directory structure recursively...
    md "%EXPORT_DIR%" 2>nul
    if not exist "%EXPORT_DIR%" (
        echo Error: Failed to create directory %EXPORT_DIR%
        echo Trying alternative method...
        REM Create parent directories first
        pushd "%~dp0..\exported"
        md "%EXPORT_NAME%\models" 2>nul
        popd
    )
)

if exist "%EXPORT_DIR%" (
    echo Successfully created/found directory: %EXPORT_DIR%
) else (
    echo CRITICAL ERROR: Could not create directory %EXPORT_DIR%
    echo This will likely cause the export to fail.
    pause
    exit /b 1
)

echo Running HSD CLI Exporter...
echo Input file: %INPUT_FILE%
echo Export name: %EXPORT_NAME%
echo Output directory: %EXPORT_DIR%
echo.

REM Check if hsdcli.exe exists in the app root, use it for better performance
if exist "%~dp0hsdcli.exe" (
    echo Using prebuilt executable: hsdcli.exe
    "%~dp0hsdcli.exe" "%INPUT_FILE%" "%OUTPUT_BASENAME%"
) else (
    echo Prebuilt executable not found, using dotnet run...
    dotnet run --project "%~dp0HSDCliExporter\HSDCliExporter.csproj" -c Release -- "%INPUT_FILE%" "%OUTPUT_BASENAME%"
)

if %ERRORLEVEL% neq 0 (
    echo.
    echo Export failed with error code %ERRORLEVEL%
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo Export completed successfully!
