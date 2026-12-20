"""Execute Part B notebook code cells in order (non-interactive)."""
from __future__ import annotations

import json
import os
import traceback
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks" / "Part_B_Data_Preparation_EDA.ipynb"
# Notebook cells use Path("..") relative to notebooks/
os.chdir(ROOT / "notebooks")
nb = json.loads(NB.read_text(encoding="utf-8"))

# Shared namespace across cells (like a notebook kernel)
env: dict = {"__name__": "__main__"}

# Provide display() fallback
def display(obj):
    print(obj)

env["display"] = display

failed = False
for i, cell in enumerate(nb["cells"]):
    if cell.get("cell_type") != "code":
        continue
    src = "".join(cell.get("source", []))
    print(f"\n===== Running cell {i} =====")
    try:
        exec(compile(src, f"cell_{i}", "exec"), env)
    except Exception:
        failed = True
        traceback.print_exc()
        break

if failed:
    raise SystemExit(1)
print("\nPart B execution completed successfully.")
