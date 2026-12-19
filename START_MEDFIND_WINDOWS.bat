@echo off
setlocal
cd /d "%~dp0"
py -3.11 "tools\windows_setup.py"
if errorlevel 1 (
  echo.
  echo MedFind could not start. Review the message above.
  pause
)
endlocal
