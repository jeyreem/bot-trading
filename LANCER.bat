@echo off
setlocal
cd /d "%~dp0"
title Bot crypto

set "PY="
py -3 --version >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if defined PY goto lancer
python --version >nul 2>nul
if not errorlevel 1 set "PY=python"
if not defined PY goto sans_python

:lancer
%PY% bot.py %*
echo.
pause
exit /b

:sans_python
echo.
echo Il manque Python sur ce PC.
echo Ouvre le Microsoft Store, cherche Python 3.13, clique sur Obtenir, puis relance ce fichier.
echo.
pause
exit /b 1
