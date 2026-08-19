@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if %errorlevel% equ 0 (
  py -3 scripts\package_skill.py %*
) else (
  python scripts\package_skill.py %*
)

exit /b %errorlevel%
