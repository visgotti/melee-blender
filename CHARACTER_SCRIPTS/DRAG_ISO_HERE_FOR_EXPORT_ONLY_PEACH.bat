@echo off
cd /d "%~dp0.."
call "DRAG_ISO_HERE.bat" --character Peach "%~1"
echo.
echo ✅ Peach export complete! 
echo 📁 Find your exported files in: final-export\exported\
echo.
