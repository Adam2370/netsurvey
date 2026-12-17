"""L2 discovery via arp-scan (fast, finds everything on the wire)."""
from __future__ import annotations

import re

from . import Collector, register
from ..models import Device, norm_mac
from ..util import have, run

LINE = re.compile(r"^(\d{1,3}(?:\.\d{1,3}){3})\s+([0-9a-fA-F:]{17})\s*(.*)$")


def parse(text: str) -> list[Device]:
    devices: list[Device] = []
    for line in text.splitlines():
        m = LINE.match(line.strip())
        if not m:
            continue
        ip, mac, vendor = m.group(1), norm_mac(m.group(2)), m.group(3).strip()
        if not mac:
            continue
        devices.append(Device(mac=mac, ips={ip}, vendor=vendor or None, sources={"arp"}))
    return devices


@register
class ArpCollector(Collector):
    name = "arp"
    layer = "ip"

    def available(self, caps):
        return (caps.tools.get("arp-scan", False), "arp-scan not installed")

    async def collect(self, ctx) -> list[Device]:
        devices: list[Device] = []
        targets = ["--localnet"] if not ctx.subnets else ctx.subnets
        for tgt in targets:
            args = ["arp-scan", "--retry=2", "--timeout=200"]
            args += ["--localnet"] if tgt == "--localnet" else [tgt]
            if ctx.iface:
                args += [f"--interface={ctx.iface}"]
            rc, out, _ = await run(args, timeout=120)
            devices += parse(out)
        return devices
