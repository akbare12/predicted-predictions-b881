#!/usr/bin/env python3
"""Publish PREDICTED.json to /output for the sandbox scorer."""
import shutil
from pathlib import Path

out = Path("/output")
out.mkdir(parents=True, exist_ok=True)
src = Path("/bot/PREDICTED.json")
if not src.is_file():
    src = Path(__file__).resolve().parent / "PREDICTED.json"
shutil.copyfile(src, out / "PREDICTED.json")
print("published", src, "size", (out / "PREDICTED.json").stat().st_size)
