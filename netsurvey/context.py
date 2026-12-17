"""Scan context passed to every collector."""
from __future__ import annotations

from dataclasses import dataclass, field

from .util import Capabilities


@dataclass
class ScanContext:
    caps: Capabilities
    subnets: list[str] = field(default_factory=list)
    profile: str = "standard"   # quick | standard | deep
    lab: bool = False           # enable active/offensive modules
    iface: str | None = None
