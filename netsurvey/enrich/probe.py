"""Light, best-effort TLS probe: flag self-signed certs on web-managed hosts.

Runs after merge. Short timeouts; any failure just leaves the flag False.
Read-only (a TLS handshake), no credentials, never writes to the device.
"""
from __future__ import annotations

import socket
import ssl
from concurrent.futures import ThreadPoolExecutor

from ..models import Device

TLS_PORTS = (443, 8443)


def _is_self_signed(ip: str, port: int) -> bool:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        with socket.create_connection((ip, port), timeout=1.5) as sock:
            with ctx.wrap_socket(sock, server_hostname=ip) as ss:
                cert = ss.getpeercert()
                if not cert:
                    # binary cert present but not parsed -> can't tell; assume not
                    return False
                subj = dict(x[0] for x in cert.get("subject", []))
                iss = dict(x[0] for x in cert.get("issuer", []))
                return bool(subj) and subj == iss
    except Exception:  # noqa: BLE001
        return False


def _probe_one(d: Device) -> None:
    port = next((p for p in TLS_PORTS if p in d.open_ports), None)
    ip = sorted(d.ips)[0] if d.ips else None
    if port and ip:
        d.self_signed = _is_self_signed(ip, port)


def probe_all(devices: list[Device]) -> None:
    targets = [d for d in devices if d.ips and (d.open_ports & set(TLS_PORTS))]
    if not targets:
        return
    with ThreadPoolExecutor(max_workers=16) as ex:
        list(ex.map(_probe_one, targets))
