@echo off
rem The studio's one command. Example: vss doctor
if not exist "%~dp0.tools\venv\Scripts\python.exe" (
  echo Not installed yet. Run: powershell -ExecutionPolicy Bypass -File install.ps1
  exit /b 1
)
pushd "%~dp0"
".tools\venv\Scripts\python.exe" -m vss %*
set CODE=%ERRORLEVEL%
popd
exit /b %CODE%
