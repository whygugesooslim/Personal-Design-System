@echo off
chcp 65001 >nul
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto use_python
py -3 -X utf8 "工具\preview.py" start
goto done
:use_python
python -X utf8 "工具\preview.py" start
:done
if errorlevel 1 pause
