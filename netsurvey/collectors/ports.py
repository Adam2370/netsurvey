"""Port/service/OS discovery via nmap XML (-sV, -O when root)."""
from __future__ import annotations

import xml.etree.ElementTree as ET

from . import Collector, register
from ..models import Device, norm_mac
from ..util import have, run


def parse(xml_text: str) -> list[Device]:
    devices: list[Device] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return devices
    for host in root.findall("host"):
        if (host.find("status") is not None
                and host.find("status").get("state") != "up"):
            continue
        dev = Device(sources={"ports"})
        for addr in host.findall("address"):
            a, t = addr.get("addr"), addr.get("addrtype")
            if t == "ipv4" or t == "ipv6":
                dev.ips.add(a)
            elif t == "mac":
                dev.mac = norm_mac(a)
                if addr.get("vendor"):
                    dev.vendor = addr.get("vendor")
        hn = host.find("hostnames/hostname")
        if hn is not None:
            dev.hostname = hn.get("name")
        osmatch = host.find("os/osmatch")
        if osmatch is not None:
            dev.os = osmatch.get("name")
        for port in host.findall("ports/port"):
            state = port.find("state")
            if state is None or state.get("state") != "open":
                continue
            pid = int(port.get("portid"))
            dev.open_ports.add(pid)
            svc = port.find("service")
            if svc is not None:
                name = svc.get("name", "")
                product = " ".join(filter(None, [svc.get("product"), svc.get("version")]))
                dev.services[f"{pid}/{port.get('protocol')}"] = (
                    f"{name} {product}".strip() or name
                )
        if dev.ips:
            devices.append(dev)
    return devices


@register
class PortsCollector(Collector):
    name = "ports"
    layer = "ip"

    def available(self, caps):
        return (caps.tools.get("nmap", False), "nmap not installed")

    async def collect(self, ctx) -> list[Device]:
        import os

        root = os.geteuid() == 0 if hasattr(os, "geteuid") else False
        profile = {
            "quick": ["--top-ports", "100", "-T4"],
            "standard": ["--top-ports", "1000", "-sV", "-T4"],
            "deep": ["-p-", "-sV", "-T4"] + (["-O"] if root else []),
        }.get(ctx.profile, ["--top-ports", "1000", "-sV", "-T4"])

        devices: list[Device] = []
        for net in ctx.subnets or []:
            args = ["nmap", "-oX", "-", "--open"] + profile + [net]
            rc, out, _ = await run(args, timeout=900)
            devices += parse(out)
        return devices
