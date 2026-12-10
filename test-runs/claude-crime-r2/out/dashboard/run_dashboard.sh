#!/bin/sh
# Starts this dashboard (made by the dashboard-builder skill): sh run_dashboard.sh
# It uses the Python that built the dashboard; if that Python is gone, it uses python3.
PY="C:\Users\iZUMi\AppData\Local\Programs\Python\Python313\python.exe"
[ -x "$PY" ] || PY=python3
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -n "$NO_BROWSER" ] || ( sleep 5; "$PY" -c "import webbrowser; webbrowser.open('http://localhost:8501')" ) &
exec "$PY" -m streamlit run "$DIR/app.py" --server.headless true --server.port 8501
