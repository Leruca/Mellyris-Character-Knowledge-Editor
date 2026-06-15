@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py knowledge_reader_gui.py
    goto :end
)

where python >nul 2>nul
if %errorlevel%==0 (
    python knowledge_reader_gui.py
    goto :end
)

echo Python was not found.
echo Install Python, or add Python to PATH, then run this file again.
echo If Python is already installed, enable the Windows Python Launcher.
pause

:end
