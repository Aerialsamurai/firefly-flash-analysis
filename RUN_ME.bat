@echo off
REM Double-click this file (Windows). It sits in the same folder as your firefly videos,
REM installs what it needs the first time, then processes every video in this folder.
cd /d "%~dp0"
where python >nul 2>nul || (echo Python is not installed. Get it from https://www.python.org/downloads/ and tick "Add Python to PATH". & pause & exit /b 1)
python -m pip install --quiet --upgrade firefly-flash-analysis 2>nul || python -m pip install --quiet "git+https://github.com/Aerialsamurai/firefly-flash-analysis"
python -m firefly_flash run "%~dp0" --plots --skip-done
echo.
echo Finished. Open the "firefly_output" folder next to your videos.
pause
