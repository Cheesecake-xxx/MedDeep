@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set MEDDEEP_DEVICE=cpu
if not exist ".venv\Scripts\python.exe" goto missing
".venv\Scripts\python.exe" -m scripts.preflight --device cpu
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m streamlit run workbench.py --server.address 127.0.0.1 --server.port 8501 %*
if errorlevel 1 goto failed
exit /b 0
:missing
echo Project environment missing. See docs/setup.md.
:failed
pause
exit /b 1
