"""Collector base class + registry.

Each collector wraps one tool, declares what hardware/binaries it needs, and
returns a list[Device]. If its requirements are missing it is SKIPPED with a
logged note, never an error — so `scan all` succeeds on a bare board.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from ..models import Device
from ..util import Capabilities

log = logging.getLogger("netsurvey")

_REGISTRY: list[type["Collector"]] = []


def register(cls: type["Collector"]) -> type["Collector"]:
    _REGISTRY.append(cls)
    return cls


def all_collectors() -> list[type["Collector"]]:
    return list(_REGISTRY)


@dataclass
class CollectorResult:
    name: str
    devices: list[Device] = field(default_factory=list)
    status: str = "ok"          # ok | skipped | error
    note: str = ""


class Collector:
    name: str = "base"
    layer: str = "ip"           # ip | service | capture | infra | radio | security | perf
    needs_hw: bool = False      # requires a USB radio

    def available(self, caps: Capabilities) -> tuple[bool, str]:
        """Override. Return (runnable, reason-if-not)."""
        return True, ""

    async def collect(self, ctx: "ScanContext") -> list[Device]:  # noqa: F821
        raise NotImplementedError

    async def run_safe(self, ctx: "ScanContext") -> CollectorResult:  # noqa: F821
        ok, reason = self.available(ctx.caps)
        if not ok:
            log.info("skip %-10s (%s)", self.name, reason)
            return CollectorResult(self.name, status="skipped", note=reason)
        try:
            devs = await self.collect(ctx)
            log.info("ok   %-10s %d device(s)", self.name, len(devs))
            return CollectorResult(self.name, devices=devs, status="ok")
        except Exception as exc:  # noqa: BLE001
            log.warning("error %-10s %s", self.name, exc)
            return CollectorResult(self.name, status="error", note=str(exc))


# Import concrete collectors so registration happens on package import.
from . import arp, ping, ports, mdns, ssdp, lldp, snmp, speed, wan, radio  # noqa: E402,F401
