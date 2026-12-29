@echo off
setlocal
title Analista de IA
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
if not exist "src\kit.py" (
  echo Extraia o arquivo ZIP inteiro para uma pasta antes de abrir este programa.
  goto fim
)
set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11) or sys.maxsize < 2**32)" >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  python -c "import sys; sys.exit(sys.version_info < (3, 11) or sys.maxsize < 2**32)" >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if exist ".venv\pronto.txt" goto rodar
if not defined PY (
  echo.
  echo  Falta o Python 3.11 ou mais novo, de 64 bits.
  echo  1. Baixe em https://www.python.org/downloads/
  echo  2. Na primeira tela do instalador, marque "Add python.exe to PATH".
  echo  3. Depois abra este arquivo de novo.
  goto fim
)
echo [1/4] Preparando o Python dentro desta pasta
%PY% -m venv .venv
if errorlevel 1 goto erro
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto erro
echo ok> ".venv\pronto.txt"
:rodar
".venv\Scripts\python.exe" src\kit.py perguntar
goto fim
:erro
echo.
echo  Nao consegui preparar o Python. Veja a mensagem acima e a sua internet.
echo  Se repetir, apague a pasta .venv e abra de novo.
:fim
echo.
pause
