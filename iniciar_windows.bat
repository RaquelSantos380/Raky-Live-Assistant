@echo off
title Raky Live Assistant
cd /d "%~dp0"
echo ==========================================
echo       RAKY LIVE ASSISTANT - TESTE
echo ==========================================
echo.
where py >nul 2>nul
if %errorlevel%==0 (
  set PY=py
) else (
  set PY=python
)
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo Nao foi possivel instalar a dependencia.
  echo Confira se o Python esta instalado.
  pause
  exit /b 1
)
echo.
%PY% app.py
pause
