@echo off
cd /d "%~dp0.."
call "DRAG_ISO_HERE.bat" --character Pikachu "%~1"
echo.
echo ✅ Pikachu export complete! 
echo 📁 Find your exported files in: final-export\exported\
echo.
