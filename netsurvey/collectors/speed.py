"""WAN throughput via ndt7-client (M-Lab). Attaches results to scan meta, not a device."""
from __future__ import annotations

import json

from . import Collector, register
from ..models import Device
from ..util import run

# module-level so the orchestrator can fold it into scan metadata
LAST_RESULT: dict = {}


@register
class SpeedCollector(Collector):
    name = "speed"
    layer = "perf"

    def available(self, caps):
        return (caps.tools.get("ndt7-client", False), "ndt7-client not installed")

    async def collect(self, ctx) -> list[Device]:
        global LAST_RESULT
        if ctx.profile == "quick":
            return []
        rc, out, _ = await run(["ndt7-client", "-format", "json", "-quiet"], timeout=90)
        try:
            data = json.loads(out.strip().splitlines()[-1]) if out.strip() else {}
            LAST_RESULT = {
                "download_mbps": round(data.get("Download", {}).get("Value", 0), 1),
                "upload_mbps": round(data.get("Upload", {}).get("Value", 0), 1),
            }
        except Exception:  # noqa: BLE001
            LAST_RESULT = {}
        return []  # speed is scan-level metadata, not a device
