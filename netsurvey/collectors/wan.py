"""WAN / internet-service facts: public IP, rDNS, ASN/provider, latency, path.

Stored in scan meta["wan"]. Every step degrades gracefully: no internet or a
missing tool just leaves that field blank, like the exe's report does.
"""
from __future__ import annotations

import asyncio
import json
import re
import socket
import urllib.request

from . import Collector, register
from ..models import Device
from ..util import have, run, run_sync

LAST: dict = {}


def _http_json(url: str, timeout: int = 6) -> dict | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "netsurvey"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except Exception:  # noqa: BLE001
        return None


def _http_text(url: str, timeout: int = 6) -> str | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "netsurvey"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode().strip()
    except Exception:  # noqa: BLE001
        return None


def _default_gateway() -> str | None:
    out = run_sync(["ip", "route", "show", "default"]) if have("ip") else ""
    m = re.search(r"default via (\d+\.\d+\.\d+\.\d+)", out)
    return m.group(1) if m else None


def _ping(host: str) -> dict:
    if not host or not have("ping"):
        return {}
    out = run_sync(["ping", "-c", "3", "-w", "4", host])
    m = re.search(r"=\s*([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)", out)  # min/avg/max/mdev
    if m:
        return {"avg_ms": float(m.group(2)), "jitter_ms": float(m.group(4))}
    return {}


def _traceroute() -> list[dict]:
    hops: list[dict] = []
    if have("traceroute"):
        out = run_sync(["traceroute", "-n", "-w", "2", "-q", "1", "-m", "8", "1.1.1.1"], timeout=40)
        for line in out.splitlines()[1:]:
            m = re.match(r"\s*(\d+)\s+(\d+\.\d+\.\d+\.\d+)\s+([\d.]+)\s*ms", line)
            if m:
                hops.append({"hop": int(m.group(1)), "addr": m.group(2), "latency_ms": float(m.group(3))})
            elif re.match(r"\s*\d+\s+\*", line):
                hops.append({"hop": int(line.split()[0]), "addr": "*", "latency_ms": None})
    return hops


def _gather() -> dict:
    info: dict = {}
    pub = _http_text("https://api.ipify.org") or _http_text("https://ifconfig.me/ip")
    info["public_ip"] = pub
    if pub:
        try:
            info["reverse_dns"] = socket.gethostbyaddr(pub)[0]
        except Exception:  # noqa: BLE001
            info["reverse_dns"] = None
        asn = _http_json(f"https://ipapi.co/{pub}/json/") or {}
        if asn:
            info["asn"] = asn.get("asn")
            info["provider"] = asn.get("org") or asn.get("isp")
            info["city"] = asn.get("city")
            info["country"] = asn.get("country_name")
    gw = _default_gateway()
    info["gateway"] = gw
    info["gateway_latency"] = _ping(gw) if gw else {}
    info["internet_latency"] = _ping("1.1.1.1")
    info["path"] = _traceroute()
    return info


@register
class WanCollector(Collector):
    name = "wan"
    layer = "perf"

    async def collect(self, ctx) -> list[Device]:
        global LAST
        LAST = await asyncio.to_thread(_gather)
        return []  # WAN facts live in scan meta, not as a device
