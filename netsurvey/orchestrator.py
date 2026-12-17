"""Runs all applicable collectors concurrently and merges results."""
from __future__ import annotations

import asyncio
import logging
import time

from .collectors import all_collectors, CollectorResult
from .context import ScanContext
from .enrich import oui
from .models import Device, merge_devices
from .util import Capabilities, default_subnets, detect_capabilities

log = logging.getLogger("netsurvey")

# which top-level `scan` verbs enable which layers
LAYER_SETS = {
    "all": {"ip", "service", "capture", "infra", "radio", "perf"},
    "quick": {"ip"},
    "ip": {"ip", "service"},
    "wifi": {"radio"},
    "security": {"security"},
    "infra": {"infra"},
}


class ScanReport:
    def __init__(self, devices: list[Device], results: list[CollectorResult], meta: dict):
        self.devices = devices
        self.results = results
        self.meta = meta


async def run_scan(
    verb: str = "all",
    *,
    subnets: list[str] | None = None,
    profile: str = "standard",
    lab: bool = False,
    iface: str | None = None,
    caps: Capabilities | None = None,
) -> ScanReport:
    caps = caps or detect_capabilities()
    subnets = subnets or default_subnets(caps)
    ctx = ScanContext(caps=caps, subnets=subnets, profile=profile, lab=lab, iface=iface)
    layers = LAYER_SETS.get(verb, LAYER_SETS["all"])

    collectors = [c() for c in all_collectors() if c.layer in layers]
    started = time.time()
    results: list[CollectorResult] = await asyncio.gather(
        *(c.run_safe(ctx) for c in collectors)
    )

    all_devices: list[Device] = []
    for r in results:
        all_devices += r.devices
    merged = merge_devices(all_devices)
    oui.enrich(merged)
    from .enrich.classify import classify_all
    from .enrich.probe import probe_all
    classify_all(merged)
    probe_all(merged)
    merged.sort(key=lambda d: (sorted(d.ips)[0] if d.ips else "zzz"))

    from .collectors.speed import LAST_RESULT as speed
    from .collectors.wan import LAST as wan_info

    meta = {
        "verb": verb,
        "profile": profile,
        "duration_s": round(time.time() - started, 1),
        "subnets": subnets,
        "device_count": len(merged),
        "speed": speed,
        "wan": wan_info,
        "collectors": {r.name: {"status": r.status, "note": r.note} for r in results},
        "capabilities": {
            "interfaces": caps.interfaces,
            "wifi_monitor": caps.wifi_monitor,
            "bluetooth": caps.bluetooth,
            "zigbee": caps.zigbee,
            "zwave": caps.zwave,
            "sdr": caps.sdr,
        },
    }
    return ScanReport(merged, list(results), meta)
