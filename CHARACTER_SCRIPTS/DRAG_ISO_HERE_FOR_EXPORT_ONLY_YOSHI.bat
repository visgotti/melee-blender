@echo off
cd /d "%~dp0.."
call "DRAG_ISO_HERE.bat" --character Yoshi "%~1"
echo.
echo ✅ Yoshi export complete! 
echo 📁 Find your exported files in: final-export\exported\
echo.
