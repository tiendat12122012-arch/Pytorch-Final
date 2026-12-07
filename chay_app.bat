@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
if not exist %PY% (
  echo Dang tao moi truong ao .venv ...
  python -m venv .venv 2>nul
  if not exist %PY% py -3.11 -m venv .venv 2>nul
  if not exist %PY% py -3.12 -m venv .venv 2>nul
)
if not exist %PY% (
  echo Khong tao duoc .venv, dung Python he thong.
  set PY=python
)
%PY% -m pip install -r requirements.txt
%PY% -m streamlit run app.py
pause
