"""Normalized device record and merge logic."""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

MAC_RE = re.compile(r"^([0-9a-f]{2}:){5}[0-9a-f]{2}$")


def norm_mac(mac: str | None) -> str | None:
    if not mac:
        return None
    mac = mac.strip().lower().replace("-", ":")
    return mac if MAC_RE.match(mac) else None


@dataclass
class Device:
    """One discovered device, keyed by MAC when known, else by IP."""
    mac: str | None = None
    ips: set[str] = field(default_factory=set)
    hostname: str | None = None
    vendor: str | None = None
    device_type: str | None = None          # legacy hint from collectors
    os: str | None = None
    open_ports: set[int] = field(default_factory=set)
    services: dict[str, str] = field(default_factory=dict)   # "port/proto" -> banner
    sources: set[str] = field(default_factory=set)           # which collectors saw it
    notes: list[str] = field(default_factory=list)
    # enrichment (filled by enrich/classify.py)
    category: str | None = None             # network|ap|camera|pos|printer|voip|tv|audio|iot|server|personal|unknown
    brand: str | None = None
    model: str | None = None
    confidence: str | None = None           # High|Medium|Low
    personal: bool = False
    self_signed: bool = False                # set by enrich/probe.py (TLS check)

    @property
    def key(self) -> str:
        return self.mac or (f"ip:{sorted(self.ips)[0]}" if self.ips else "unknown")

    def merge(self, other: "Device") -> None:
        self.ips |= other.ips
        self.open_ports |= other.open_ports
        self.services.update(other.services)
        self.sources |= other.sources
        self.notes += [n for n in other.notes if n not in self.notes]
        for attr in ("mac", "hostname", "vendor", "device_type", "os"):
            if not getattr(self, attr) and getattr(other, attr):
                setattr(self, attr, getattr(other, attr))

    def to_row(self) -> dict:
        d = asdict(self)
        d["ips"] = sorted(self.ips)
        d["open_ports"] = sorted(self.open_ports)
        d["sources"] = sorted(self.sources)
        return d


def merge_devices(devices: list[Device]) -> list[Device]:
    """Collapse by MAC first, then by shared IP."""
    by_mac: dict[str, Device] = {}
    no_mac: list[Device] = []
    for d in devices:
        if d.mac:
            if d.mac in by_mac:
                by_mac[d.mac].merge(d)
            else:
                by_mac[d.mac] = d
        else:
            no_mac.append(d)

    ip_index: dict[str, Device] = {ip: dev for dev in by_mac.values() for ip in dev.ips}
    for d in no_mac:
        hit = next((ip_index[ip] for ip in d.ips if ip in ip_index), None)
        if hit:
            hit.merge(d)
        else:
            by_mac[d.key] = d
            for ip in d.ips:
                ip_index[ip] = d
    return list(by_mac.values())
