"""SQLite persistence + baseline diff engine."""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

from .models import Device
from .util import user_base

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started REAL NOT NULL,
    site TEXT,
    client TEXT,
    meta TEXT
);
CREATE TABLE IF NOT EXISTS devices (
    scan_id INTEGER NOT NULL,
    dkey TEXT NOT NULL,
    mac TEXT,
    data TEXT NOT NULL,
    FOREIGN KEY(scan_id) REFERENCES scans(id)
);
CREATE INDEX IF NOT EXISTS idx_dev_scan ON devices(scan_id);
"""


class Store:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path).expanduser() if path else user_base() / ".netsurvey" / "netsurvey.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.executescript(SCHEMA)

    def save_scan(self, devices: list[Device], meta: dict) -> int:
        cur = self.db.execute(
            "INSERT INTO scans(started, site, client, meta) VALUES (?,?,?,?)",
            (time.time(), meta.get("site"), meta.get("client"), json.dumps(meta)),
        )
        scan_id = cur.lastrowid
        self.db.executemany(
            "INSERT INTO devices(scan_id, dkey, mac, data) VALUES (?,?,?,?)",
            [(scan_id, d.key, d.mac, json.dumps(d.to_row())) for d in devices],
        )
        self.db.commit()
        return scan_id

    def last_scan_id(self, before: int | None = None) -> int | None:
        q = "SELECT id FROM scans"
        if before:
            q += f" WHERE id < {int(before)}"
        q += " ORDER BY id DESC LIMIT 1"
        row = self.db.execute(q).fetchone()
        return row[0] if row else None

    def load_devices(self, scan_id: int) -> dict[str, dict]:
        rows = self.db.execute(
            "SELECT dkey, data FROM devices WHERE scan_id=?", (scan_id,)
        ).fetchall()
        return {k: json.loads(v) for k, v in rows}

    def diff(self, new_id: int, old_id: int | None) -> dict:
        new = self.load_devices(new_id)
        old = self.load_devices(old_id) if old_id else {}
        added = [new[k] for k in new if k not in old]
        removed = [old[k] for k in old if k not in new]
        changed = []
        for k in new:
            if k in old and set(new[k].get("open_ports", [])) != set(old[k].get("open_ports", [])):
                changed.append({"key": k, "before": old[k]["open_ports"], "after": new[k]["open_ports"]})
        return {"added": added, "removed": removed, "changed": changed}
