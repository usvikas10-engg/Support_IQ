@echo off
setlocal
title SupportIQ - Local launcher
cd /d "%~dp0"
if not exist "supportiq_local.py" (
  echo Please extract the entire SupportIQ ZIP before starting the launcher.
  pause
  exit /b 1
)
if exist "C:\Python314\python.exe" (
  "C:\Python314\python.exe" -I -S "supportiq_local.py"
) else (
  where py >nul 2>&1
  if errorlevel 1 (
    python -I -S "supportiq_local.py"
  ) else (
    py -3 -I -S "supportiq_local.py"
  )
)
if errorlevel 1 (
  echo.
  echo SupportIQ could not start. Please share the last error lines.
  pause
  exit /b 1
)
endlocal
