"""Live-host sweep via fping (fallback when arp-scan is unavailable)."""
from __future__ import annotations

from . import Collector, register
from ..models import Device
from ..util import run


def parse(text: str) -> list[Device]:
    devices: list[Device] = []
    for line in text.splitlines():
        ip = line.strip().split()[0] if line.strip() else ""
        if ip.count(".") == 3:
            devices.append(Device(ips={ip}, sources={"ping"}))
    return devices


@register
class PingCollector(Collector):
    name = "ping"
    layer = "ip"

    def available(self, caps):
        return (caps.tools.get("fping", False), "fping not installed")

    async def collect(self, ctx) -> list[Device]:
        devices: list[Device] = []
        for net in ctx.subnets or []:
            rc, out, _ = await run(["fping", "-a", "-q", "-g", net], timeout=120)
            devices += parse(out)
        return devices
