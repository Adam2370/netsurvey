"""Render a scan to a client PDF via WeasyPrint + Jinja2."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

TPL_DIR = Path(__file__).parent / "templates"


def _context(report) -> dict:
    devices = [d.to_row() for d in report.devices]
    active = sum(1 for c in report.meta["collectors"].values() if c["status"] == "ok")
    skipped = sum(1 for c in report.meta["collectors"].values() if c["status"] == "skipped")
    service_count = sum(len(d["services"]) for d in devices)
    return {
        "meta": report.meta,
        "devices": devices,
        "site": report.meta.get("site"),
        "client": report.meta.get("client"),
        "contract": report.meta.get("contract"),
        "date": dt.date.today().isoformat(),
        "active": active,
        "skipped": skipped,
        "service_count": service_count,
    }


def write_pdf(report, out_dir: str) -> str | None:
    out = Path(out_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    env = Environment(loader=FileSystemLoader(str(TPL_DIR)),
                      autoescape=select_autoescape(["html"]))
    html = env.get_template("report.html").render(**_context(report))
    path = out / "netsurvey-report.pdf"
    try:
        from weasyprint import HTML  # imported lazily so JSON works without it
        HTML(string=html).write_pdf(str(path))
        return str(path)
    except Exception as exc:  # noqa: BLE001
        # fall back to writing the HTML so the scan is never lost
        hpath = out / "netsurvey-report.html"
        hpath.write_text(html)
        return str(hpath) + f"  (PDF skipped: {exc})"
