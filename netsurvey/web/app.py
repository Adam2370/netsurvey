"""FastAPI dashboard: run scans, view the latest results, download the report."""
from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from ..orchestrator import run_scan
from ..store import Store
from ..util import user_base

app = FastAPI(title="NetSurvey")
TPL = (Path(__file__).parent / "templates" / "dashboard.html").read_text()
OUT = user_base() / "netsurvey-out"

# in-memory scan state (single-user lab appliance)
_state: dict = {"running": False, "verb": None, "started": 0.0,
                "finished": 0.0, "device_count": 0, "error": None}


def _latest() -> dict:
    store = Store()
    sid = store.last_scan_id()
    if not sid:
        return {"meta": {}, "devices": []}
    row = store.db.execute("SELECT meta FROM scans WHERE id=?", (sid,)).fetchone()
    meta = json.loads(row[0]) if row and row[0] else {}
    return {"meta": meta, "devices": list(store.load_devices(sid).values())}


async def _run_and_store(verb: str) -> None:
    loop = asyncio.get_event_loop()
    _state.update(running=True, verb=verb, started=time.time(), error=None)
    try:
        report = await run_scan(verb)
        Store().save_scan(report.devices, report.meta)
        # report writers are sync/CPU — keep them off the event loop
        from ..report.json_report import write_json
        from ..report.pdf import write_pdf
        await loop.run_in_executor(None, write_json, report, str(OUT))
        await loop.run_in_executor(None, write_pdf, report, str(OUT))
        _state["device_count"] = report.meta.get("device_count", 0)
    except Exception as exc:  # noqa: BLE001
        _state["error"] = str(exc)
    finally:
        _state.update(running=False, finished=time.time())


@app.post("/api/scan")
async def start_scan(verb: str = "all") -> JSONResponse:
    if _state["running"]:
        return JSONResponse({"started": False, "reason": "a scan is already running"}, status_code=409)
    if verb not in ("all", "quick", "ip", "infra"):
        verb = "all"
    # mark running synchronously so the first status poll never races to "done"
    _state.update(running=True, verb=verb, started=time.time(), error=None)
    asyncio.create_task(_run_and_store(verb))
    return JSONResponse({"started": True, "verb": verb})


@app.get("/api/status")
def status() -> JSONResponse:
    s = dict(_state)
    s["elapsed"] = round((time.time() - s["started"]) if s["running"] and s["started"] else 0, 0)
    return JSONResponse(s)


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
        label = d.get("hostname") or (d.get("ips") or ["?"])[0]
        nodes.append({"data": {"id": nid, "label": label, "type": d.get("device_type") or "host"}})
        edges.append({"data": {"source": "gw", "target": nid}})
    return JSONResponse({"nodes": nodes, "edges": edges})


@app.get("/report.pdf")
def report_pdf():
    for name in ("netsurvey-report.pdf", "netsurvey-report.html"):
        p = OUT / name
        if p.exists():
            media = "application/pdf" if p.suffix == ".pdf" else "text/html"
            return FileResponse(str(p), media_type=media, filename=p.name)
    return JSONResponse({"error": "no report yet"}, status_code=404)


@app.get("/report.json")
def report_json():
    p = OUT / "netsurvey-scan.json"
    if p.exists():
        return FileResponse(str(p), media_type="application/json", filename=p.name)
    return JSONResponse({"error": "no report yet"}, status_code=404)


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return TPL


def serve(host: str = "0.0.0.0", port: int = 8787) -> None:
    import uvicorn
    uvicorn.run(app, host=host, port=port)
