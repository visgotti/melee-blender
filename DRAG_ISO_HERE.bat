@echo off
setlocal enabledelayedexpansion

:: Store the directory of this script for consistent path resolution
set "SCRIPT_BASE_DIR=%~dp0"

:: Initialize variables
set "SKIP_ANIMATIONS="
set "SKIP_MODELS="
set "ONLY_CHARACTER="
set "BLEND_ONLY="
set "ISO_PATH="

:: Parse command line arguments
:parse_args
if "%~1"=="" goto :done_parsing

if /i "%~1"=="--skip-animations" (
    set "SKIP_ANIMATIONS=1"
    shift
    goto :parse_args
)

if /i "%~1"=="--skip-models" (
    set "SKIP_MODELS=1"
    shift
    goto :parse_args
)

if /i "%~1"=="--character" (
    if "%~2"=="" (
        echo Error: --character option requires a character name
        pause
        exit /b 1
    )
    set "ONLY_CHARACTER=%~2"
    shift
    shift
    goto :parse_args
)

if /i "%~1"=="--blend-only" (
    set "BLEND_ONLY=1"
    shift
    goto :parse_args
)

:: If we get here, assume it's the ISO path
if "%ISO_PATH%"=="" (
    set "ISO_PATH=%~1"
    shift
    goto :parse_args
) else (
    echo Error: Unexpected argument: %~1
    echo.
    goto :show_usage
)

:done_parsing

if "%~1"=="--skip-models" (
    set "SKIP_MODELS=1"
    shift
) else if "%~2"=="--skip-models" (
    set "SKIP_MODELS=1"
)

:: Print parsed arguments for debugging
echo.
echo === Parsed Arguments ===
echo ISO_PATH: %ISO_PATH%
echo SKIP_ANIMATIONS: %SKIP_ANIMATIONS%
echo SKIP_MODELS: %SKIP_MODELS%
echo ONLY_CHARACTER: %ONLY_CHARACTER%
echo BLEND_ONLY: %BLEND_ONLY%
echo ========================
echo.

:: Check if a file was provided
if "%ISO_PATH%"=="" (
    :show_usage
    echo Please provide an ISO file path.
    echo.
    echo Usage: %~nx0 [options] path_to_iso.iso
    echo.
    echo Available options:
    echo --skip-animations    Skip animation extraction and go straight to final export
    echo --skip-models        Skip model extraction but still process animations
    echo --character NAME     Process only the specified character
    echo --blend-only         Only process final blend export step
    pause
    exit /b 1
)

:: Set the export path first to check if files exist
set "export_path=%SCRIPT_BASE_DIR%iso-export\exported"

:: Check if export directory already has files
set "files_exist="
for /f %%i in ('dir /b "%export_path%" 2^>nul ^| find /c /v ""') do set "file_count=%%i"

if defined file_count if %file_count% gtr 1000 (
    echo Found %file_count% files already exported in: %export_path%
    echo Skipping ISO export step...
    goto :skip_iso_export
)

:: Get the full path of the provided file
set "iso_path=%ISO_PATH%"

:: Check if the file has .iso extension
set "ext=%iso_path:~-4%"
if /i not "%ext%"==".iso" (
    echo Error: The provided file is not an ISO file: %iso_path%
    echo Please provide a valid .iso file.
    pause
    exit /b 1
)

:: Check if the ISO file exists
if not exist "%iso_path%" (
    echo Error: The ISO file does not exist.
    pause
    exit /b 1
)

:: Display what we're about to do
echo Exporting ISO: %iso_path%
echo To directory: %export_path%
echo.

:: Call the export script
call "%SCRIPT_BASE_DIR%iso-export\app\run_export.bat" "%iso_path%" "%export_path%"

:: Check if the export was successful
if %errorlevel% neq 0 (
    echo.
    echo Export failed with error code %errorlevel%
    pause
    exit /b %errorlevel%
)

echo.
echo Export completed successfully!

:skip_iso_export
echo.
echo Starting HSD character exports...
if defined ONLY_CHARACTER echo Only processing character: %ONLY_CHARACTER%
echo.

:: Create a temporary batch file to process the JSON
call :process_hsd_exports

pause
goto :eof

:process_hsd_exports
:: Process each character from dat_file_mappings.json dynamically
:: Parse JSON directly in batch file

echo Processing character exports from dat_file_mappings.json...
echo.

:: Read the JSON file line by line and extract needed info
set "current_character="
set "neutral_file="
set "base_file="
set "animation_file="
set "character_list="

for /f "usebackq delims=" %%i in ("%SCRIPT_BASE_DIR%dat_file_mappings.json") do (
    call :parse_json_line "%%i"
)

:: After all exports are done, run the final export step for each character
if defined character_list (
    echo.
    echo Starting final model exports...
    if defined SKIP_ANIMATIONS echo (With --skip-animations flag)
    if defined SKIP_MODELS echo (With --skip-models flag)
    if defined ONLY_CHARACTER echo (Only processing character: %ONLY_CHARACTER%)
    echo.
    echo Character list: %character_list%
    echo.
    
    :: Use a simple approach to process each character
    call :process_all_characters
    
    if defined ONLY_CHARACTER (
        echo Single character export complete: %ONLY_CHARACTER%
    ) else (
        echo All final model exports completed!
    )
    
    echo.
    echo ================================================
    echo EXPORT PROCESS COMPLETE!
    echo.
    echo Your final exported files can be found at:
    echo %SCRIPT_BASE_DIR%final-export\exported\
    echo.
    echo Each character will have a .blend file and optionally a .glb file
    echo depending on your export options.
    echo ================================================
    echo.
)

goto :eof

:process_all_characters
:: Dynamic approach - process each character from the character_list
echo Processing characters from list: %character_list%
if defined ONLY_CHARACTER (
    echo Only processing character: %ONLY_CHARACTER%
    echo.
    
    :: Verify character exists in the list
    set "character_found="
    for %%a in (%character_list%) do (
        if /i "%%a"=="%ONLY_CHARACTER%" set "character_found=1"
    )
    
    if not defined character_found (
        echo.
        echo ERROR: Character "%ONLY_CHARACTER%" not found in the character list!
        echo Available characters: %character_list%
        echo.
        pause
        exit /b 1
    )
)
echo.

:: First, export all character models if not skipping
if not defined SKIP_MODELS (
    echo First, exporting all character models...
    echo.
    :: Find all characters in the JSON and export their models
    for %%a in (%character_list%) do (
        if defined ONLY_CHARACTER (
            if /i "%%a"=="%ONLY_CHARACTER%" (
                :: Find the corresponding DAT file for this character
                call :find_and_export_character_model "%%a"
            ) else (
                echo Skipping model export for %%a ^(only processing %ONLY_CHARACTER%^)
            )
        ) else (
            :: Find the corresponding DAT file for this character
            call :find_and_export_character_model "%%a"
        )
    )
    echo.
    echo Model exports completed!
    echo.
)

:: Then, export all animations if not skipping
if not defined SKIP_ANIMATIONS (
    echo Next, exporting all character animations...
    echo.
    :: Find all characters in the JSON and export their animations
    for %%a in (%character_list%) do (
        if defined ONLY_CHARACTER (
            if /i "%%a"=="%ONLY_CHARACTER%" (
                :: Find the corresponding animation files for this character
                call :find_and_export_character_animations "%%a"
            ) else (
                echo Skipping animation export for %%a ^(only processing %ONLY_CHARACTER%^)
            )
        ) else (
            :: Find the corresponding animation files for this character
            call :find_and_export_character_animations "%%a"
        )
    )
    echo.
    echo Animation exports completed!
    echo.
)

:: Now do the final export for each character
echo Now processing final exports for all characters...
if defined ONLY_CHARACTER (
    echo Only processing character: %ONLY_CHARACTER%
)
echo.
:: Loop through each character in the comma-separated list
for %%a in (%character_list%) do (
    call :process_character "%%a"
)

goto :eof

:find_and_export_character_model
set "char_to_export=%~1"
echo Finding model file for %char_to_export%...

:: Read the JSON file line by line to find the right character and its DAT file
set "found_character="
set "character_dat_file="

for /f "usebackq delims=" %%i in ("%SCRIPT_BASE_DIR%dat_file_mappings.json") do (
    set "line=%%i"
    set "line=!line: =!"
    set "line=!line:"=!"
    
    :: Check if this is our character
    echo !line! | findstr /c:"character:%char_to_export%" >nul
    if not errorlevel 1 (
        set "found_character=1"
    ) else if defined found_character (
        :: If we've found our character, look for baseOutfit
        echo !line! | findstr /c:"baseOutfit:" >nul
        if not errorlevel 1 (
            for /f "tokens=1,* delims=:" %%a in ("!line!") do (
                set "temp=%%b"
                set "temp=!temp:,=!"
                set "temp=!temp: =!"
                set "character_dat_file=!temp!"
            )
            goto :found_model_file
        )
    )
)

:found_model_file
if defined character_dat_file (
    echo Found DAT file for %char_to_export%: %character_dat_file%
    call :export_character "%character_dat_file%" "%char_to_export%"
) else (
    echo WARNING: Could not find DAT file for %char_to_export% in the JSON
)

goto :eof

:find_and_export_character_animations
set "char_to_export=%~1"
echo Finding animation files for %char_to_export%...

:: Read the JSON file line by line to find the right character and its animation files
set "found_character="
set "character_base_file="
set "character_animation_file="

for /f "usebackq delims=" %%i in ("%SCRIPT_BASE_DIR%dat_file_mappings.json") do (
    set "line=%%i"
    set "line=!line: =!"
    set "line=!line:"=!"
    
    :: Check if this is our character
    echo !line! | findstr /c:"character:%char_to_export%" >nul
    if not errorlevel 1 (
        set "found_character=1"
    ) else if defined found_character (
        :: If we've found our character, look for baseFile
        echo !line! | findstr /c:"baseFile:" >nul
        if not errorlevel 1 (
            for /f "tokens=1,* delims=:" %%a in ("!line!") do (
                set "temp=%%b"
                set "temp=!temp:,=!"
                set "temp=!temp: =!"
                set "character_base_file=!temp!"
            )
        )
        
        :: Look for animationFile
        echo !line! | findstr /c:"animationFile:" >nul
        if not errorlevel 1 (
            for /f "tokens=1,* delims=:" %%a in ("!line!") do (
                set "temp=%%b"
                set "temp=!temp:,=!"
                set "temp=!temp: =!"
                set "character_animation_file=!temp!"
            )
            goto :found_animation_files
        )
    )
)

:found_animation_files
if defined character_base_file if defined character_animation_file (
    echo Found animation files for %char_to_export%:
    echo Base: %character_base_file%
    echo Animation: %character_animation_file%
    call :export_animations "%character_base_file%" "%character_animation_file%" "%char_to_export%"
) else (
    echo WARNING: Could not find animation files for %char_to_export% in the JSON
)

goto :eof

:process_character
set "char_to_check=%~1"
if defined ONLY_CHARACTER (
    if /i not "%char_to_check%"=="%ONLY_CHARACTER%" (
        echo Skipping final export for %char_to_check% ^(only processing %ONLY_CHARACTER%^)
        goto :eof
    )
)
)
echo Processing final export for %char_to_check%...
call :export_final_model "%char_to_check%"
goto :eof

:parse_json_line
set "line=%~1"

:: Remove leading/trailing spaces and quotes
set "line=%line: =%"
set "line=%line:"=%"

:: Check if this line contains character name
echo %line% | findstr /c:"character:" >nul
if not errorlevel 1 (
    :: Extract character name - find the part after "character:"
    for /f "tokens=1,* delims=:" %%a in ("%line%") do (
        set "temp=%%b"
        set "temp=!temp:,=!"
        set "temp=!temp: =!"
        set "current_character=!temp!"
        
        :: Add to the character list for final export
        if defined character_list (
            set "character_list=!character_list!,!temp!"
        ) else (
            set "character_list=!temp!"
        )
    )
    set "neutral_file="
    set "base_file="
    set "animation_file="
)

goto :eof

:export_character
set "dat_file=%~1"
set "character_name=%~2"
set "full_dat_path=%export_path%\%dat_file%"
echo Exporting %character_name% from dat file: %dat_file% at path: %export_path%

:: Check if the neutral outfit file exists
if not exist "%full_dat_path%" (
    echo ERROR: Could not find neutral outfit file for %character_name%: %dat_file%
    echo Expected at: %full_dat_path%
    echo.
    goto :eof
)

:: Make sure the output directory exists
set "hsd_export_dir=%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\models"
echo Output directory will be: %hsd_export_dir%
if not exist "%hsd_export_dir%" (
    echo Creating directory structure: %hsd_export_dir%
    md "%hsd_export_dir%" 2>nul
    if not exist "%hsd_export_dir%" (
        echo Failed to create directory. Trying step by step...
        md "%SCRIPT_BASE_DIR%hsd-export\exported" 2>nul
        md "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%" 2>nul
        md "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\models" 2>nul
    )
)

if exist "%hsd_export_dir%" (
    echo Successfully created/verified directory: %hsd_export_dir%
) else (
    echo CRITICAL ERROR: Could not create directory %hsd_export_dir%
    echo Cannot proceed with export. Skipping %character_name%.
    goto :eof
)

:: Call the HSD export script with corrected parameters
call "%SCRIPT_BASE_DIR%hsd-export\app\export.bat" "%full_dat_path%" "%character_name%" "%hsd_export_dir%"

if %errorlevel% neq 0 (
    echo ERROR: Failed to export %character_name% with error code %errorlevel%
) else (
    echo Successfully exported %character_name%!
)

echo.
goto :eof

:export_animations
set "base_file=%~1"
set "animation_file=%~2"
set "character_name=%~3"
set "full_base_path=%export_path%\%base_file%"
set "full_animation_path=%export_path%\%animation_file%"
echo Exporting animations for %character_name% from base file: %base_file% and animation file: %animation_file%

:: Check if the base file exists
if not exist "%full_base_path%" (
    echo ERROR: Could not find base file for %character_name%: %base_file%
    echo Expected at: %full_base_path%
    echo.
    goto :eof
)

:: Check if the animation file exists
if not exist "%full_animation_path%" (
    echo ERROR: Could not find animation file for %character_name%: %animation_file%
    echo Expected at: %full_animation_path%
    echo.
    goto :eof
)

:: Make sure the animation output directory exists
set "animation_export_dir=%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\animations"
echo Animation output directory will be: %animation_export_dir%
if not exist "%animation_export_dir%" (
    echo Creating animation directory structure: %animation_export_dir%
    md "%animation_export_dir%" 2>nul
    if not exist "%animation_export_dir%" (
        echo Failed to create directory. Trying step by step...
        md "%SCRIPT_BASE_DIR%hsd-export\exported" 2>nul
        md "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%" 2>nul
        md "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\animations" 2>nul
    )
)

:: Call the HSD animation export script
call "%SCRIPT_BASE_DIR%hsd-export\app\export-animations.bat" "%full_base_path%" "%full_animation_path%" "%animation_export_dir%"

if %errorlevel% neq 0 (
    echo ERROR: Failed to export animations for %character_name% with error code %errorlevel%
) else (
    echo Successfully exported animations for %character_name%!
)

echo.
goto :eof

:export_final_model
set "character_name=%~1"
echo Processing final export for %character_name%...

:: Create the command with proper path variables
set "smd_path=%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\models\%character_name%.smd"
set "dae_path=%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\models\%character_name%.dae"
set "anim_path=%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\animations"
set "blend_output=%SCRIPT_BASE_DIR%final-export\exported\%character_name%.blend"

:: Check if input files exist
if not exist "%smd_path%" (
    if defined SKIP_MODELS (
        echo WARNING: No SMD file for %character_name%, but --skip-models flag is set.
        echo Will attempt to proceed with final export anyway.
    ) else (
        echo ERROR: Could not find SMD file for %character_name%
        echo Expected at: %smd_path%
        echo Skipping final export for this character.
        echo.
        goto :eof
    )
)

if not exist "%dae_path%" (
    if defined SKIP_MODELS (
        echo WARNING: No DAE file for %character_name%, but --skip-models flag is set.
        echo Will attempt to proceed with final export anyway.
    ) else (
        echo ERROR: Could not find DAE file for %character_name%
        echo Expected at: %dae_path%
        echo Skipping final export for this character.
        echo.
        goto :eof
    )
)

if not exist "%anim_path%" (
    if defined SKIP_ANIMATIONS (
        echo WARNING: No animations directory for %character_name%, but --skip-animations flag is set.
        echo Creating empty animations directory at: %anim_path%
        md "%anim_path%" 2>nul
        if not exist "%anim_path%" (
            echo Failed to create directory. Trying step by step...
            md "%SCRIPT_BASE_DIR%hsd-export\exported" 2>nul
            md "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%" 2>nul
            md "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\animations" 2>nul
        )
    ) else (
        echo ERROR: Could not find animations directory for %character_name%
        echo Expected at: %anim_path%
        echo Skipping final export for this character.
        echo.
        goto :eof
    )
)

:: Create necessary directories for skipped steps
if defined SKIP_MODELS (
    echo Creating models directory for skipped step...
    if not exist "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\models" (
        md "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\models" 2>nul
        if not exist "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\models" (
            md "%SCRIPT_BASE_DIR%hsd-export\exported" 2>nul
            md "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%" 2>nul
            md "%SCRIPT_BASE_DIR%hsd-export\exported\%character_name%\models" 2>nul
        )
    )
)

:: Create output directory if it doesn't exist
echo Creating final export directory...
if not exist "%SCRIPT_BASE_DIR%final-export\exported" (
    md "%SCRIPT_BASE_DIR%final-export\exported" 2>nul
    if not exist "%SCRIPT_BASE_DIR%final-export\exported" (
        md "%SCRIPT_BASE_DIR%final-export" 2>nul
        md "%SCRIPT_BASE_DIR%final-export\exported" 2>nul
    )
)

:: Run the final export command
if defined BLEND_ONLY (
    echo Running final export command ^(blend-only mode^):
    echo call "%SCRIPT_BASE_DIR%final-export\app\smd_anim_batch.bat" "%smd_path%" "%dae_path%" "%anim_path%" "%blend_output%" --batch
    
    :: Store current directory and change to script directory
    set "original_dir=%cd%"
    cd /d "%SCRIPT_BASE_DIR%final-export\app"
    call "smd_anim_batch.bat" "%smd_path%" "%dae_path%" "%anim_path%" "%blend_output%" --batch
    set "export_result=%errorlevel%"
    cd /d "%original_dir%"
) else (
    echo Running final export command:
    echo call "%SCRIPT_BASE_DIR%final-export\app\smd_anim_batch.bat" "%smd_path%" "%dae_path%" "%anim_path%" "%blend_output%" --glb --batch
    
    :: Store current directory and change to script directory
    set "original_dir=%cd%"
    cd /d "%SCRIPT_BASE_DIR%final-export\app"
    call "smd_anim_batch.bat" "%smd_path%" "%dae_path%" "%anim_path%" "%blend_output%" --glb --batch
    set "export_result=%errorlevel%"
    cd /d "%original_dir%"
)

if %export_result% neq 0 (
    echo ERROR: Failed final export for %character_name% with error code %export_result%
) else (
    echo Successfully completed final export for %character_name%!
)

echo.
goto :eof


