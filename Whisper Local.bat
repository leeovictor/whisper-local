@echo off
rem Inicia o Whisper Local sem janela de console.
rem Para ver logs, troque pythonw por python e remova "start".
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" whisper_local.py %*
