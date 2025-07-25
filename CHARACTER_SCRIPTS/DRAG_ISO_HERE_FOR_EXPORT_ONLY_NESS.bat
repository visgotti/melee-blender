@echo off
cd /d "%~dp0.."
call "DRAG_ISO_HERE.bat" --character Ness "%~1"
echo.
echo ✅ Ness export complete! 
echo 📁 Find your exported files in: final-export\exported\
echo.
