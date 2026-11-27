@echo off
REM Double-click this file (Windows). It sits in the same folder as your firefly videos,
REM installs what it needs the first time, then processes every video in this folder.
cd /d "%~dp0"
where python >nul 2>nul || (echo Python is not installed. Get it from https://www.python.org/downloads/ and tick "Add Python to PATH". & pause & exit /b 1)
REM Install straight from GitHub as a zip (no git needed). Not from PyPI: that name is not ours.
python -m pip install --quiet --upgrade "https://github.com/Aerialsamurai/firefly-flash-analysis/archive/refs/heads/main.zip" 2>nul
python -c "import firefly_flash" 2>nul || (echo Could not install firefly-flash-analysis. Check your internet connection and try again. & pause & exit /b 1)
REM "%~dp0." not "%~dp0": a trailing backslash before the closing quote would swallow the options that follow.
python -m firefly_flash run "%~dp0." --plots --skip-done
echo.
echo Finished. Open the "firefly_output" folder next to your videos.
pause
