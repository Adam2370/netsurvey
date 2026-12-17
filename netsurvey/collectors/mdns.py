"""Zero-conf / service discovery via avahi-browse (Apple, Chromecast, printers, Matter)."""
from __future__ import annotations

from . import Collector, register
from ..models import Device
from ..util import run

TYPE_HINTS = {
    "_printer": "printer", "_ipp": "printer", "_pdl-datastream": "printer",
    "_airplay": "media", "_googlecast": "media", "_raop": "media",
    "_matter": "iot", "_hap": "iot", "_homekit": "iot",
    "_ssh": "server", "_sftp-ssh": "server", "_workstation": "workstation",
}


def parse(text: str) -> list[Device]:
    devices: list[Device] = []
    for line in text.splitlines():
        # resolved record format: =;iface;proto;name;type;domain;host;ip;port;txt
        if not line.startswith("="):
            continue
        parts = line.split(";")
        if len(parts) < 8:
            continue
        svc_type, host, ip = parts[4], parts[6], parts[7]
        if ip.count(".") != 3:
            continue
        dtype = next((v for k, v in TYPE_HINTS.items() if k in svc_type), None)
        devices.append(Device(
            ips={ip},
            hostname=host.rstrip(".") or None,
            device_type=dtype,
            services={svc_type: host},
            sources={"mdns"},
        ))
    return devices


@register
class MdnsCollector(Collector):
    name = "mdns"
    layer = "service"

    def available(self, caps):
        return (caps.tools.get("avahi-browse", False), "avahi-browse not installed")

    async def collect(self, ctx) -> list[Device]:
        rc, out, _ = await run(["avahi-browse", "-a", "-r", "-t", "-p"], timeout=45)
        return parse(out)
