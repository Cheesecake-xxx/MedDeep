@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set MEDDEEP_DEVICE=cuda
if not exist ".venv-gpu\Scripts\python.exe" goto missing
".venv-gpu\Scripts\python.exe" -m scripts.preflight --device cuda
if errorlevel 1 goto failed
".venv-gpu\Scripts\python.exe" -m streamlit run workbench.py --server.address 127.0.0.1 --server.port 8501 %*
if errorlevel 1 goto failed
exit /b 0
:missing
echo CUDA project environment missing. See docs/setup.md.
:failed
pause
exit /b 1
