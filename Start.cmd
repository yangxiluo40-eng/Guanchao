@echo off
setlocal
pushd "%~dp0"
title Guanchao - Local service
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  python -X utf8 server.py
  goto end
)
py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  py -3 -X utf8 server.py
  goto end
)
echo Python 3.10 or later is required. See README.md for details.
:end
popd
pause
