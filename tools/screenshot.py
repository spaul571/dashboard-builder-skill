"""Dev tool (not part of the skill): screenshot a generated dashboard or page, and list every
network request that leaves this computer.

    python tools/screenshot.py dashboard <app folder> <out.png> [height] [width] [screen]
    python tools/screenshot.py page <index.html> <out.png> [height] [width] [screen]

"screen" captures only the visible window instead of the whole page, to see what fits on one
screen. Set APP_PYTHON to run the Streamlit app on another Python (to compare versions).
Needs Playwright and Microsoft Edge (no browser download).
"""
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

LOCAL = ("http://127.0.0.1", "http://localhost", "file:", "data:", "blob:", "ws://127.0.0.1")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def shoot(mode, target, out, height=2600, width=1440, whole=True, app_python=None):
    """Save a screenshot; return the requests that left this computer."""
    proc = None
    if mode == "dashboard":
        port = free_port()
        proc = subprocess.Popen([app_python or os.environ.get("APP_PYTHON", sys.executable), "-m", "streamlit", "run",
                                 "app.py", "--server.headless", "true", "--server.port", str(port)], cwd=target,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        url = f"http://127.0.0.1:{port}/"
        for _ in range(60):
            try:
                urllib.request.urlopen(url + "_stcore/health", timeout=2)
                break
            except OSError:
                time.sleep(1)
    else:
        url = Path(target).resolve().as_uri()
    external = []
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge")
            page = browser.new_page(viewport={"width": width, "height": height})
            page.on("request", lambda r: None if r.url.startswith(LOCAL) else external.append(r.url))
            page.goto(url, wait_until="networkidle")
            page.wait_for_selector(".js-plotly-plot .main-svg", timeout=90000)
            time.sleep(5)
            page.screenshot(path=str(out), full_page=whole)
            browser.close()
    finally:
        if proc:
            proc.terminate()
    return external


def main():
    mode, target, out = sys.argv[1:4]
    height = int(sys.argv[4]) if len(sys.argv) > 4 else 2600
    width = int(sys.argv[5]) if len(sys.argv) > 5 else 1440
    whole = not (len(sys.argv) > 6 and sys.argv[6] == "screen")
    external = shoot(mode, target, out, height, width, whole)
    print("saved", out)
    print("requests leaving this computer:", external or "none")


if __name__ == "__main__":
    main()
