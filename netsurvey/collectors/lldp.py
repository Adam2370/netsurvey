"""Switch/neighbor discovery via lldpctl (which switch port we're plugged into)."""
from __future__ import annotations

import json

from . import Collector, register
from ..models import Device, norm_mac
from ..util import run


def parse(json_text: str) -> list[Device]:
    devices: list[Device] = []
    try:
        data = json.loads(json_text)
    except (json.JSONDecodeError, ValueError):
        return devices
    ifaces = data.get("lldp", {}).get("interface", [])
    if isinstance(ifaces, dict):
        ifaces = [ifaces]
    for iface in ifaces:
        for _name, body in iface.items() if isinstance(iface, dict) else []:
            chassis = body.get("chassis", {}) if isinstance(body, dict) else {}
            for sysname, cdata in (chassis.items() if isinstance(chassis, dict) else []):
                mac = None
                cid = cdata.get("id", {}) if isinstance(cdata, dict) else {}
                if cid.get("type") == "mac":
                    mac = norm_mac(cid.get("value"))
                dev = Device(
                    mac=mac,
                    hostname=sysname,
                    device_type="switch",
                    sources={"lldp"},
                    notes=[f"LLDP neighbor on local port"],
                )
                mgmt = cdata.get("mgmt-ip") if isinstance(cdata, dict) else None
                if isinstance(mgmt, str):
                    dev.ips.add(mgmt)
                elif isinstance(mgmt, list):
                    dev.ips |= {m for m in mgmt if isinstance(m, str)}
                if dev.mac or dev.ips:
                    devices.append(dev)
    return devices


@register
class LldpCollector(Collector):
    name = "lldp"
    layer = "infra"

    def available(self, caps):
        return (caps.tools.get("lldpctl", False), "lldpd/lldpctl not installed")

    async def collect(self, ctx) -> list[Device]:
        rc, out, _ = await run(["lldpctl", "-f", "json"], timeout=20)
        return parse(out)
