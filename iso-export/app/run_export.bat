@echo off
echo Running mexTool CLI to export ISO contents...
echo.
echo Usage: run_export.bat [ISO_PATH] [EXPORT_DIR]
echo   ISO_PATH   - Path to the GameCube ISO file
echo   EXPORT_DIR - Directory to export files to
echo.

REM Check if CLI tool exists
if not exist "%~dp0mexTool_cli\mexTool.exe" (
    echo ERROR: CLI mexTool not found at %~dp0mexTool_cli\mexTool.exe
    echo Please run build_cli.bat first to build the CLI version
    exit /b 1
)

REM Set the ISO path and export directory from command line args or use defaults
if "%~1"=="" (
  echo ERROR: No ISO path provided.
  exit /b 1
) else (
    set ISO_PATH="%~1"
)

if "%~2"=="" (
  echo ERROR: No export directory provided.
) else (
    set EXPORT_DIR="%~2"
)

echo ISO Path: %ISO_PATH%
echo Export Directory: %EXPORT_DIR%
echo.
echo Starting export... this may take a minute.
REM Run the mexTool CLI directly
"%~dp0mexTool_cli\mexTool.exe" --export-iso %ISO_PATH% %EXPORT_DIR%

if %ERRORLEVEL% EQU 0 (
    echo.
    echo Export completed successfully!
    echo Check the export directory for your files.
) else (
    echo.
    echo Export failed with error code: %ERRORLEVEL%
)

echo.
