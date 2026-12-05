import json
from pathlib import Path

# ---------- Project directory ----------
PROJECT_FOLDER = Path(__file__).resolve().parent.parent

# ---------- Load simulation configuration ----------
with open(PROJECT_FOLDER / "simulation_config.json", "r") as f:
    CONFIG = json.load(f)
