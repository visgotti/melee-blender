@echo off
cd /d "%~dp0.."
call "DRAG_ISO_HERE.bat" --character Samus "%~1"
echo.
echo ✅ Samus export complete! 
echo 📁 Find your exported files in: final-export\exported\
echo.
