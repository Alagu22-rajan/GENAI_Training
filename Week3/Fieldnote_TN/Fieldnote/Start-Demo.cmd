@echo off
setlocal
cd /d "%~dp0"
set MODE=demo
set TN_TRACE=0
set API_URL=http://127.0.0.1:8000
if not exist .venv-demo\Scripts\python.exe (
  py -3.12 -m venv .venv-demo
  if errorlevel 1 goto failed
)
set "PY=.venv-demo\Scripts\python.exe"
if not exist .venv-demo\installed (
  "%PY%" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
  "%PY%" -m pip check
  if errorlevel 1 goto failed
  echo ready>.venv-demo\installed
)
echo Open http://127.0.0.1:8501 when the servers are ready
"%PY%" start.py
if errorlevel 1 goto failed
exit /b
:failed
echo Check Python 3.12 and the messages above.
pause
