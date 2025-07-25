@echo off
cd /d "%~dp0.."
call "DRAG_ISO_HERE.bat" --character Mewtwo "%~1"
echo.
echo ✅ Mewtwo export complete! 
echo 📁 Find your exported files in: final-export\exported\
echo.
