"""Render a scan to a full, branded multi-section PDF (parity with the exe)."""
from __future__ import annotations

import base64
import datetime as dt
import os
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..enrich.classify import CATEGORY_LABELS, CATEGORY_ORDER
from .findings import build_findings, site_summary

TPL_DIR = Path(__file__).parent / "templates"
LOGO = Path(__file__).parent / "assets" / "logo.png"

LIMITATIONS = (
    "This survey was read-only: no settings were changed, no password or login of any kind "
    "was used, and firewall rules, VLAN settings and switch ports were not reviewed unless a "
    "device reported them. Devices that were off, asleep or on another network at the time may "
    "be missing. A device type marked Low or Medium confidence is likely but not confirmed, and "
    "the maker inferred from a MAC address is often the maker of the network chip rather than of "
    "the device. Personal phones, tablets and laptops (randomized MAC addresses) are counted but "
    "not listed. Latency figures and link speed are not internet bandwidth, and the internet path "
    "beyond the gateway belongs to the internet provider and was recorded, not scanned."
)


def _logo_uri() -> str:
    try:
        return "data:image/png;base64," + base64.b64encode(LOGO.read_bytes()).decode()
    except Exception:  # noqa: BLE001
        return ""


def _dev_name(d: dict) -> str:
    if d.get("hostname"):
        return d["hostname"]
    if d.get("brand"):
        return f"{d['brand']} {d.get('category','device')}".strip()
    return (d.get("vendor") or "Device")


def _group_devices(devices: list[dict]):
    groups = []
    for cat in CATEGORY_ORDER:
        if cat == "personal":
            continue
        members = [d for d in devices if d.get("category") == cat and not d.get("personal")]
        if members:
            groups.append((CATEGORY_LABELS.get(cat, cat.title()), members))
    return groups


def _context(report) -> dict:
    devices = [d.to_row() if hasattr(d, "to_row") else d for d in report.devices]
    for d in devices:
        d["display_name"] = _dev_name(d)
        d["ip_str"] = ", ".join(d.get("ips", []))
        d["ports_str"] = ", ".join(str(p) for p in d.get("open_ports", []))

    meta = report.meta
    wan = meta.get("wan") or {}
    speed = meta.get("speed") or {}
    findings = build_findings(report.devices, meta)
    summary = site_summary(report.devices, meta)
    groups = _group_devices(devices)
    personal_count = sum(1 for d in devices if d.get("personal"))

    high_med = sum(1 for f in findings if f["severity"] in ("High", "Medium"))
    provider = wan.get("provider")
    dur = meta.get("duration_s", 0)
    now = dt.datetime.now()

    exec_lines = []
    nd = meta.get("device_count", len(devices))
    subs = ", ".join(meta.get("subnets", []) or []) or "the local network"
    exec_lines.append(
        f"This survey covered {subs} and found {nd} responding device(s): "
        + ", ".join(f"{len(m)} {lbl.lower()}" for lbl, m in groups) + "."
        if groups else f"This survey covered {subs} and found {nd} responding device(s)."
    )
    if provider:
        sp = (f" The speed test measured {speed.get('download_mbps')} Mbps down and "
              f"{speed.get('upload_mbps')} Mbps up." if speed.get("download_mbps") else "")
        exec_lines.append(f"The site's internet service is provided by {provider}.{sp}")
    elif speed.get("download_mbps"):
        exec_lines.append(f"The speed test measured {speed['download_mbps']} Mbps down and {speed.get('upload_mbps')} Mbps up.")
    exec_lines.append(f"The survey found {len(findings)} item(s) to review, {high_med} of them high or medium.")
    exec_lines.append(f"The scan took {dur} seconds. NetSurvey never scans for more than 30 minutes.")

    return {
        "logo_uri": _logo_uri(),
        "company": meta.get("company") or os.environ.get("NETSURVEY_COMPANY", "Your Company"),
        "technician": meta.get("technician") or os.environ.get("NETSURVEY_TECH", "Hassana Adamou"),
        "site": meta.get("site") or "Network Site Survey",
        "address": meta.get("site_address") or "",
        "client": meta.get("client") or "",
        "date": now.strftime("%m/%d/%Y"),
        "duration": dur,
        "meta": meta,
        "wan": wan,
        "speed": speed,
        "exec_lines": exec_lines,
        "summary": summary,
        "groups": groups,
        "personal_count": personal_count,
        "findings": findings,
        "device_count": nd,
        "limitations": LIMITATIONS,
    }


def write_pdf(report, out_dir: str) -> str | None:
    out = Path(out_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    env = Environment(loader=FileSystemLoader(str(TPL_DIR)),
                      autoescape=select_autoescape(["html"]))
    html = env.get_template("report.html").render(**_context(report))
    path = out / "netsurvey-report.pdf"
    try:
        from weasyprint import HTML
        HTML(string=html).write_pdf(str(path))
        return str(path)
    except Exception as exc:  # noqa: BLE001
        hpath = out / "netsurvey-report.html"
        hpath.write_text(html)
        return str(hpath) + f"  (PDF skipped: {exc})"
