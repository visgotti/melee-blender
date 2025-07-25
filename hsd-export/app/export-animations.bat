@echo off
cd /d "%~dp0"

REM Check if all required arguments are provided
if "%~1"=="" (
    echo Usage: %~nx0 baseFile ajFile outputDir
    echo Example: %~nx0 "test/marth/raw/PlMs.dat" "test/marth/raw/PlMsAJ.dat" "test_output/marth/"
    exit /b 1
)
if "%~2"=="" (
    echo Usage: %~nx0 baseFile ajFile outputDir
    echo Example: %~nx0 "test/marth/raw/PlMs.dat" "test/marth/raw/PlMsAJ.dat" "test_output/marth/"
    exit /b 1
)
if "%~3"=="" (
    echo Usage: %~nx0 baseFile ajFile outputDir
    echo Example: %~nx0 "test/marth/raw/PlMs.dat" "test/marth/raw/PlMsAJ.dat" "test_output/marth/"
    exit /b 1
)

REM Check if hsdcli-anim.exe exists in the app root, use it for better performance
if exist "%~dp0hsdcli-anim.exe" (
    echo Using prebuilt animation exporter: hsdcli-anim.exe
    "%~dp0hsdcli-anim.exe" -baseFile "%~1" -ajFile "%~2" -outputDir "%~3" --verbose
) else (
    echo Prebuilt animation exporter not found, using dotnet run...
    dotnet run --project HSDCliAnimExporter/HSDCliAnimExporter.csproj -c Release -- -baseFile "%~1" -ajFile "%~2" -outputDir "%~3" --verbose
)