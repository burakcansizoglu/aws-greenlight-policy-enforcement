#!/usr/bin/env python3
"""Remove only this checkout's disposable Python environment and vendor model cache."""
from pathlib import Path
import shutil
root=Path(__file__).resolve().parent
for name in (".venv",".vendor"):
    candidate=root/name
    if candidate.is_symlink(): raise SystemExit(f"Refusing a symlink: {name}")
    if candidate.exists():
        target=candidate.resolve()
        if target.parent!=root or target.name!=name: raise SystemExit("Cleanup target escaped checkout")
        shutil.rmtree(target)
        print(f"Removed {name}")
print("No cloud infrastructure was provisioned by this lab; evidence is retained.")
