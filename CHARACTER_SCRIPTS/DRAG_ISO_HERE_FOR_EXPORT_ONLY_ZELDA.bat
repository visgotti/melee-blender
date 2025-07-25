@echo off
cd /d "%~dp0.."
call "DRAG_ISO_HERE.bat" --character Zelda "%~1"
echo.
echo ✅ Zelda export complete! 
echo 📁 Find your exported files in: final-export\exported\
echo.
