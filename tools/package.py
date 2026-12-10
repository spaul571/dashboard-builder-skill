"""Dev tool: zip the skill folder as dist/dashboard-builder.zip, without caches.

    python tools/package.py
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "dashboard-builder.zip"
OUT.parent.mkdir(exist_ok=True)
files = [f for f in sorted((ROOT / "dashboard-builder").rglob("*")) if f.is_file() and "__pycache__" not in f.parts]
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write(f, f.relative_to(ROOT))
print(f"wrote {OUT} ({len(files)} files)")
