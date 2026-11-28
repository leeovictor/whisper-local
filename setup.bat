@echo off
rem Prepara o Whisper Local nesta pasta (sem instalador, sem administrador).
rem Opções: setup.bat -Cpu | -Gpu | -Model small
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
pause
