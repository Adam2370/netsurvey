"""MAC -> vendor enrichment.

Uses the `manuf` library if installed (ships an IEEE OUI DB), otherwise a small
built-in prefix table. Never fails; fills device.vendor only when empty.
"""
from __future__ import annotations

from ..models import Device

_FALLBACK = {
    "74:fa:29": "Ubiquiti",
    "90:d3:cf": "Askey",
    "8c:44:a5": "Cisco",
    "00:11:62": "Star Micronics",
    "b8:27:eb": "Raspberry Pi",
    "dc:a6:32": "Raspberry Pi",
    "e4:5f:01": "Raspberry Pi",
}

try:  # optional, better coverage
    from manuf import manuf  # type: ignore

    _parser = manuf.MacParser()
except Exception:  # noqa: BLE001
    _parser = None


def lookup(mac: str) -> str | None:
    if _parser is not None:
        try:
            v = _parser.get_manuf_long(mac) or _parser.get_manuf(mac)
            if v:
                return v
        except Exception:  # noqa: BLE001
            pass
    return _FALLBACK.get(mac.lower()[:8])


def enrich(devices: list[Device]) -> None:
    for d in devices:
        if not d.vendor and d.mac:
            d.vendor = lookup(d.mac)
