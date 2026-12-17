"""UPnP/SSDP discovery (TVs, NVRs, media, IoT) — pure Python, no external tool."""
from __future__ import annotations

import asyncio
import socket

from . import Collector, register
from ..models import Device

MSEARCH = (
    "M-SEARCH * HTTP/1.1\r\n"
    "HOST: 239.255.255.250:1900\r\n"
    'MAN: "ssdp:discover"\r\n'
    "MX: 2\r\n"
    "ST: ssdp:all\r\n\r\n"
).encode()


def classify(server: str, st: str) -> str | None:
    blob = (server + " " + st).lower()
    if any(x in blob for x in ("camera", "nvr", "hikvision", "dahua", "onvif")):
        return "camera"
    if any(x in blob for x in ("tv", "roku", "dial", "mediarenderer")):
        return "media"
    if "printer" in blob:
        return "printer"
    if "internetgatewaydevice" in blob or "router" in blob:
        return "gateway"
    return "iot"


def _parse_response(data: bytes, ip: str) -> Device:
    server = st = ""
    for ln in data.decode(errors="replace").splitlines():
        low = ln.lower()
        if low.startswith("server:"):
            server = ln.split(":", 1)[1].strip()
        elif low.startswith("st:"):
            st = ln.split(":", 1)[1].strip()
    return Device(
        ips={ip},
        device_type=classify(server, st),
        services={"ssdp": server or st},
        sources={"ssdp"},
    )


async def discover(timeout: float = 3.0) -> list[Device]:
    loop = asyncio.get_event_loop()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    sock.setblocking(False)
    found: dict[str, Device] = {}
    try:
        await loop.sock_sendto(sock, MSEARCH, ("239.255.255.250", 1900))
        end = loop.time() + timeout
        while loop.time() < end:
            try:
                data, addr = await asyncio.wait_for(loop.sock_recvfrom(sock, 2048), timeout=0.5)
            except asyncio.TimeoutError:
                continue
            ip = addr[0]
            dev = _parse_response(data, ip)
            if ip in found:
                found[ip].merge(dev)
            else:
                found[ip] = dev
    finally:
        sock.close()
    return list(found.values())


@register
class SsdpCollector(Collector):
    name = "ssdp"
    layer = "service"

    async def collect(self, ctx) -> list[Device]:
        return await discover()
