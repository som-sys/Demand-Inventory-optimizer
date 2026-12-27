"""Central settings. Change here, not inside the modules."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs"
PBI_DIR = ROOT / "powerbi" / "data"
for d in (DATA_DIR, OUT_DIR, PBI_DIR):
    d.mkdir(parents=True, exist_ok=True)

# SQLite works out of the box. For MySQL set an env var, e.g.
#   export DATABASE_URL="mysql+pymysql://user:password@localhost:3306/inventory"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'inventory.db'}")

HORIZON = 28                 # forecast horizon in days
BACKTEST_FOLDS = 4           # rolling-origin folds of HORIZON days each
SIM_FOLDS = 3                # last N folds used for policy simulation (fold 0 is calibration only)
SERVICE_LEVELS = [0.90, 0.95, 0.975, 0.99]
DEFAULT_SERVICE_LEVEL = 0.95
SEED = 42
