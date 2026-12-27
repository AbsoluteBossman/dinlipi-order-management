@echo off
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py -3
if not exist .venv\Scripts\python.exe %PY% -m venv .venv || goto :error
call .venv\Scripts\activate.bat || goto :error
python -m pip install -q -r requirements.txt || goto :error
python manage.py migrate || goto :error
python manage.py seed_demo --if-empty || goto :error
start "" cmd /c "timeout /t 4 >nul & start http://127.0.0.1:8000/"
python manage.py runserver
goto :eof
:error
echo.
echo Setup failed. Check that Python 3.10 or newer is installed and you are online.
pause
