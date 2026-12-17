"""FastAPI dashboard: latest scan as a table + Cytoscape topology."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

from ..store import Store

app = FastAPI(title="NetSurvey")
TPL = (Path(__file__).parent / "templates" / "dashboard.html").read_text()


def _latest() -> dict:
    store = Store()
    sid = store.last_scan_id()
    if not sid:
        return {"meta": {}, "devices": []}
    meta_row = store.db.execute("SELECT meta FROM scans WHERE id=?", (sid,)).fetchone()
    meta = json.loads(meta_row[0]) if meta_row and meta_row[0] else {}
    return {"meta": meta, "devices": list(store.load_devices(sid).values())}


@app.get("/api/latest")
def latest() -> JSONResponse:
    return JSONResponse(_latest())


@app.get("/api/graph")
def graph() -> JSONResponse:
    data = _latest()
    nodes = [{"data": {"id": "gw", "label": "Gateway", "type": "gateway"}}]
    edges = []
    for i, d in enumerate(data["devices"]):
        nid = f"n{i}"
        label = (d.get("hostname") or (d.get("ips") or ["?"])[0])
        nodes.append({"data": {"id": nid, "label": label,
                               "type": d.get("device_type") or "host"}})
        edges.append({"data": {"source": "gw", "target": nid}})
    return JSONResponse({"nodes": nodes, "edges": edges})


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return TPL


def serve(host: str = "0.0.0.0", port: int = 8787) -> None:
    import uvicorn
    uvicorn.run(app, host=host, port=port)
