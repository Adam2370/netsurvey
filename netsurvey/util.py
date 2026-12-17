"""Shared helpers: tool execution, capability detection, logging."""
from __future__ import annotations

import asyncio
import ipaddress
import logging
import os
import shutil
import socket
import subprocess
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger("netsurvey")


def user_base() -> Path:
    """Home dir of the invoking user, even under sudo (so outputs don't go to /root)."""
    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user:
        try:
            import pwd
            return Path(pwd.getpwnam(sudo_user).pw_dir)
        except Exception:  # noqa: BLE001
            pass
    return Path.home()


def have(tool: str) -> bool:
    """True if an external tool is on PATH."""
    return shutil.which(tool) is not None


async def run(cmd: list[str], timeout: int = 120) -> tuple[int, str, str]:
    """Run a command async; never raises. Returns (rc, stdout, stderr)."""
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return proc.returncode or 0, out.decode(errors="replace"), err.decode(errors="replace")
    except asyncio.TimeoutError:
        log.warning("timeout: %s", " ".join(cmd))
        return 124, "", "timeout"
    except FileNotFoundError:
        return 127, "", f"{cmd[0]} not found"
    except Exception as exc:  # noqa: BLE001 - collectors must never crash the run
        log.warning("run failed %s: %s", cmd[0], exc)
        return 1, "", str(exc)


def run_sync(cmd: list[str], timeout: int = 60) -> str:
    try:
        return subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout, check=False
        ).stdout
    except Exception:  # noqa: BLE001
        return ""


@dataclass
class Capabilities:
    interfaces: list[str]
    wifi_monitor: bool
    bluetooth: bool
    zigbee: bool
    zwave: bool
    sdr: bool
    tools: dict[str, bool]


def detect_capabilities() -> Capabilities:
    """Inspect interfaces and USB radios so collectors can self-skip."""
    interfaces = []
    try:
        interfaces = [i[1] for i in socket.if_nameindex() if i[1] != "lo"]
    except Exception:  # noqa: BLE001
        pass

    lsusb = run_sync(["lsusb"]) if have("lsusb") else ""
    iw = run_sync(["iw", "dev"]) if have("iw") else ""

    tools = {
        t: have(t)
        for t in [
            "arp-scan", "nmap", "fping", "masscan", "avahi-browse", "nbtscan",
            "snmpwalk", "lldpctl", "tshark", "tcpdump", "iw", "kismet",
            "bluetoothctl", "rtl_433", "iperf3", "ndt7-client", "weasyprint",
        ]
    }
    return Capabilities(
        interfaces=interfaces,
        wifi_monitor=("type monitor" in iw) or ("AWUS" in lsusb),
        bluetooth=have("bluetoothctl"),
        zigbee=("0451:" in lsusb or "10c4:ea60" in lsusb),  # TI / CP210x dongles
        zwave=("0658:0200" in lsusb),                       # Aeotec Z-Stick
        sdr=("0bda:2838" in lsusb or "rtl_433" in tools and tools["rtl_433"]),
        tools=tools,
    )


def default_subnets(caps: Capabilities) -> list[str]:
    """Best-effort local /24s from `ip -o addr`."""
    nets: list[str] = []
    out = run_sync(["ip", "-o", "-4", "addr", "show"]) if have("ip") else ""
    for line in out.splitlines():
        parts = line.split()
        for p in parts:
            if "/" in p and not p.startswith("127."):
                try:
                    net = ipaddress.ip_interface(p).network
                    if net.prefixlen >= 22:
                        nets.append(str(net))
                except ValueError:
                    continue
    return sorted(set(nets))
