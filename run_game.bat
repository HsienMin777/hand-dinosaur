@echo off
REM Launches Hand Dinosaur using the dedicated virtual environment at C:\dev_envs\hand_dino_venv.
REM That venv lives outside this folder on purpose: MediaPipe's native model loader cannot
REM resolve paths containing non-ASCII characters (this project's own path has Chinese
REM characters in it), so MediaPipe must be installed somewhere ASCII-only.
cd /d "%~dp0"
"C:\dev_envs\hand_dino_venv\Scripts\python.exe" DINO_game.py
pause
