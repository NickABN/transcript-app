@echo off
REM Lanzador de Transcript Typer. Doble clic para abrir la app.
cd /d "%~dp0"
python transcript_typer.py
if errorlevel 1 pause
