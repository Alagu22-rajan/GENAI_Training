@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto check
py -3.12 -m venv .venv
if errorlevel 1 goto fail
:check
"%PY%" -c "import sys,struct; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8"
if errorlevel 1 goto fail
"%PY%" -c "import numpy; assert numpy.__version__=='2.3.5'" >nul 2>&1
if not errorlevel 1 goto dependencies
echo Installing or repairing NumPy in the project environment...
"%PY%" -m pip install --no-cache-dir --force-reinstall --only-binary=:all: --no-deps numpy==2.3.5
if errorlevel 1 goto fail
:dependencies
"%PY%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto fail
"%PY%" -m pip check
if errorlevel 1 goto fail
"%PY%" -c "import numpy,faiss,onnxruntime,sklearn,streamlit,assistant_flow;print('Ready - NumPy',numpy.__version__)"
if errorlevel 1 goto fail
"%PY%" -m streamlit run app.py --server.address 127.0.0.1
if errorlevel 1 goto fail
exit /b
:fail
echo Check the error above. This launcher expects Python 3.12 x64 and the Windows py launcher.
pause
exit /b 1
