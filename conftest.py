from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
for rel in ("ingestion/src", "modeling/src"):
    candidate = ROOT / rel
    if candidate.exists():
        sys.path.insert(0, str(candidate))

