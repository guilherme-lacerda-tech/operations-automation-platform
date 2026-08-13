from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from operations_automation_platform.pipeline import run


output_dir = ROOT / "data" / "generated"
result = run(ROOT / "data" / "sample" / "devices.json", ROOT / "data" / "generated" / "events.jsonl")
print(result)
