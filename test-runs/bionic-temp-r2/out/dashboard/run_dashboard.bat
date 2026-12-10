@echo off
rem Starts this dashboard (made by the dashboard-builder skill). Double-click it, or run it in a terminal.
rem It uses the Python that built the dashboard; if that Python is gone, it uses "python".
set "PY=C:\Users\iZUMi\AppData\Local\Programs\Python\Python313\python.exe"
if not exist "%PY%" set "PY=python"
if not defined NO_BROWSER start "" /b "%PY%" -c "import time, webbrowser; time.sleep(5); webbrowser.open('http://localhost:8501')"
"%PY%" -m streamlit run "%~dp0app.py" --server.headless true --server.port 8501
pause
