"""JSON export of a scan."""
from __future__ import annotations

import json
from pathlib import Path


def write_json(report, out_dir: str) -> str:
    out = Path(out_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    path = out / "netsurvey-scan.json"
    payload = {"meta": report.meta, "devices": [d.to_row() for d in report.devices]}
    path.write_text(json.dumps(payload, indent=2))
    return str(path)
