"""Generate severity-ranked findings and the site-summary counts from a scan."""
from __future__ import annotations

from ..models import Device

_SEV_ORDER = {"High": 0, "Medium": 1, "Low": 2}
_INFRA = {"network", "ap", "camera", "printer", "pos", "voip", "server"}


def _names(devices: list[Device]) -> str:
    out = []
    for d in devices:
        ip = sorted(d.ips)[0] if d.ips else "?"
        label = d.hostname or d.brand or (d.vendor or "device")
        out.append(f"{label} at {ip}")
    return "; ".join(out)


def build_findings(devices: list[Device], meta: dict) -> list[dict]:
    f: list[dict] = []

    def has(port):
        return [d for d in devices if port in d.open_ports]

    telnet = has(23)
    if telnet:
        f.append(dict(severity="High", title="Telnet exposed",
                      detail=f"{len(telnet)} device(s) answer on Telnet (port 23), which sends credentials in clear text: {_names(telnet)}.",
                      recommendation="Disable Telnet and use SSH instead; if the device cannot, restrict it to a management VLAN."))

    ftp = has(21)
    if ftp:
        f.append(dict(severity="Medium", title="FTP exposed",
                      detail=f"{len(ftp)} device(s) answer on FTP (port 21), which sends credentials in clear text: {_names(ftp)}.",
                      recommendation="Disable FTP or replace it with SFTP/FTPS."))

    http_only = [d for d in devices if 80 in d.open_ports and not (d.open_ports & {443, 8443})
                 and d.category in _INFRA]
    if http_only:
        f.append(dict(severity="High", title="Management pages on plain HTTP",
                      detail=f"{len(http_only)} device(s) offer their admin page only over plain HTTP, so passwords cross the network unencrypted: {_names(http_only)}.",
                      recommendation="Turn on HTTPS for the admin page (or disable web admin) and change any password used over HTTP."))

    mgmt = [d for d in devices if (d.open_ports & {80, 443, 8080, 8443}) and d.category in _INFRA]
    if mgmt:
        f.append(dict(severity="Medium", title="Management pages open to the LAN",
                      detail=f"{len(mgmt)} device(s) answer with a web management page to any device on the network: {_names(mgmt)}.",
                      recommendation="Limit management access to a management VLAN or to the technician's address, and confirm default passwords were changed."))

    risky = {445: "SMB file sharing", 3389: "Remote Desktop (RDP)", 1433: "Microsoft SQL", 3306: "MySQL"}
    for port, label in risky.items():
        hit = has(port)
        if hit:
            f.append(dict(severity="Medium", title=f"{label} exposed",
                          detail=f"{len(hit)} device(s) expose {label} (port {port}) to the LAN: {_names(hit)}.",
                          recommendation=f"Confirm {label} should be reachable here; if not, firewall it off or move it to a restricted segment."))

    gw_count = sum(1 for d in devices if d.category == "network")
    if not meta.get("wan", {}).get("backup"):
        f.append(dict(severity="Medium", title="No backup internet detected",
                      detail="No second internet connection or failover router (Peplink, Cradlepoint, LTE/5G) was found. An ISP outage would take down POS, phones and payments together.",
                      recommendation="Add a second internet connection with automatic failover if card payments or phones must keep working during an outage."))

    self_signed = [d for d in devices if d.self_signed]
    if self_signed:
        f.append(dict(severity="Low", title="Self-signed certificates",
                      detail=f"{len(self_signed)} device(s) use a self-signed certificate, so browsers warn and the page identity cannot be checked: {_names(self_signed)}.",
                      recommendation="Install a trusted certificate where the device supports it, or document the certificate fingerprint."))

    unknown = [d for d in devices if d.category == "unknown"]
    if unknown:
        f.append(dict(severity="Low", title="Unidentified devices",
                      detail=f"{len(unknown)} device(s) could not be identified from the evidence: {_names(unknown)}.",
                      recommendation="Ask the site which equipment these are, label them, and remove anything that is not needed."))

    personal = sum(1 for d in devices if d.personal)
    if personal:
        f.append(dict(severity="Low", title="Personal devices on the business network",
                      detail=f"{personal} personal device(s) (phones/tablets, often with randomized MAC addresses) are on the business network with no guest separation.",
                      recommendation="Put personal and guest devices on a separate guest SSID/VLAN kept off the POS and corporate network."))

    if len(meta.get("subnets", []) or []) <= 1 and len(devices) > 3:
        f.append(dict(severity="Medium", title="Flat network, no VLAN segmentation",
                      detail="All devices share a single network with no VLAN separation between POS, staff, cameras and guests.",
                      recommendation="Segment the network: separate VLANs for POS/EPOS, corporate, cameras and guest Wi-Fi."))

    f.sort(key=lambda x: _SEV_ORDER.get(x["severity"], 9))
    return f


def site_summary(devices: list[Device], meta: dict) -> list[tuple[str, str]]:
    def count(cat):
        return sum(1 for d in devices if d.category == cat)

    def label(cat, singular):
        n = count(cat)
        if not n:
            return "None found"
        brands = sorted({d.brand for d in devices if d.category == cat and d.brand})
        tail = f" ({', '.join(brands)})" if brands else ""
        return f"{n}{tail}"

    wan = meta.get("wan", {}) or {}
    rows = [
        ("Internet Provider", wan.get("provider") or "Not identified"),
        ("ISP Router / Gateway", wan.get("gateway") or "Not identified"),
        ("Backup Internet", "Detected" if wan.get("backup") else "No backup internet detected"),
        ("Firewalls / Routers", label("network", "router")),
        ("Access Points", label("ap", "AP")),
        ("Cameras / Recorders", label("camera", "camera")),
        ("POS / Payment", label("pos", "POS")),
        ("Printers", label("printer", "printer")),
        ("Phones (VoIP)", label("voip", "phone")),
        ("TVs / Displays", label("tv", "display")),
        ("Audio", label("audio", "audio")),
        ("Smart-Home / IoT", label("iot", "device")),
        ("Servers / Computers", label("server", "host")),
        ("Personal Devices", str(sum(1 for d in devices if d.personal)) + " (counted, not listed)"),
    ]
    return rows
