"""Classify each device into a category with a brand and a confidence level.

Mirrors the exe's equipment-inventory grouping: network, ap, camera, pos,
printer, voip, tv, audio, iot, server, personal, unknown.
"""
from __future__ import annotations

from ..models import Device

# vendor keyword -> (category, brand, confidence)
VENDOR_RULES: list[tuple[tuple[str, ...], str, str, str]] = [
    (("fortinet", "fortigate"), "network", "Fortinet", "High"),
    (("palo alto", "sonicwall", "pfsense", "watchguard"), "network", "Firewall", "High"),
    (("cisco", "meraki"), "network", "Cisco", "High"),
    (("aruba", "hpe aruba"), "network", "Aruba", "High"),
    (("ubiquiti",), "network", "Ubiquiti", "High"),
    (("netgear", "zyxel", "d-link", "mikrotik", "juniper"), "network", "", "Medium"),
    (("tp-link", "tplink", "tenda"), "network", "TP-Link", "Medium"),
    (("askey", "arris", "technicolor", "sagemcom", "actiontec"), "network", "ISP router", "High"),
    (("hikvision", "dahua", "axis comm", "reolink", "amcrest", "uniview", "lorex"), "camera", "", "High"),
    (("star micronics",), "printer", "Star Micronics", "High"),
    (("epson", "brother", "canon", "lexmark", "zebra", "hewlett", "hp inc"), "printer", "", "High"),
    (("square",), "pos", "Square", "Medium"),
    (("clover", "verifone", "ingenico", "pax ", "toast"), "pos", "", "High"),
    (("yealink", "polycom", "grandstream", "snom", "fanvil", "obihai"), "voip", "", "High"),
    (("roku", "vizio", "tcl", "hisense"), "tv", "", "High"),
    (("samsung", "lg elec", "sony", "philips", "panasonic"), "tv", "", "Medium"),
    (("sonos", "bose", "denon", "yamaha", "harman"), "audio", "", "High"),
    (("nest", "ecobee", "honeywell", "tuya", "shelly", "espressif", "tasmota", "yeelight", "lifx"), "iot", "", "Medium"),
    (("raspberry",), "server", "Raspberry Pi", "Medium"),
    (("apple", "google", "samsung elec", "huawei", "xiaomi", "oneplus"), "personal", "", "Low"),
]

PORT_RULES: list[tuple[set[int], str, str]] = [
    ({554}, "camera", "Medium"),
    ({9100, 515, 631}, "printer", "Medium"),
    ({5060, 5061}, "voip", "Medium"),
    ({32400}, "tv", "Medium"),
]

TYPE_MAP = {"camera": "camera", "media": "tv", "printer": "printer",
            "gateway": "network", "iot": "iot", "ble": "personal"}

CATEGORY_LABELS = {
    "network": "Network Equipment", "ap": "Access Points", "camera": "Cameras & Recorders",
    "pos": "POS & Payment", "printer": "Printers", "voip": "Phones (VoIP)",
    "tv": "TVs & Displays", "audio": "Audio", "iot": "Smart-Home & IoT",
    "server": "Servers & Computers", "personal": "Personal Devices", "unknown": "Unidentified Devices",
}
# order shown in the report
CATEGORY_ORDER = ["network", "ap", "camera", "pos", "printer", "voip", "tv",
                  "audio", "iot", "server", "unknown", "personal"]


def is_locally_administered(mac: str | None) -> bool:
    """Randomized / privacy MAC (likely a personal phone/tablet)."""
    if not mac:
        return False
    try:
        return bool(int(mac.split(":")[0], 16) & 0x02)
    except ValueError:
        return False


def _vendor_hit(vendor: str):
    v = vendor.lower()
    for keys, cat, brand, conf in VENDOR_RULES:
        if any(k in v for k in keys):
            return cat, (brand or vendor.split()[0]), conf
    return None


def classify(d: Device) -> None:
    vendor = d.vendor or ""
    cat = brand = conf = None

    hit = _vendor_hit(vendor) if vendor else None
    if hit:
        cat, brand, conf = hit

    # port-based signal (upgrades or sets category)
    for ports, pcat, pconf in PORT_RULES:
        if d.open_ports & ports:
            if not cat or conf == "Low":
                cat, conf = pcat, pconf
            elif cat == pcat:
                conf = "High"

    # collector hint (mdns/ssdp)
    if not cat and d.device_type in TYPE_MAP:
        cat, conf = TYPE_MAP[d.device_type], conf or "Medium"

    # access point refinement
    hn = (d.hostname or "").lower()
    if cat == "network" and any(x in hn for x in ("u6", "uap", "-ap", "unifi-ap", "a.p.")):
        cat = "ap"

    # SSH/host fallback
    if not cat:
        if d.open_ports and d.open_ports <= {22}:
            cat, conf = "server", "Low"
        elif is_locally_administered(d.mac):
            cat, conf = "personal", "Low"
        else:
            cat, conf = "unknown", "Low"

    d.personal = (cat == "personal") or is_locally_administered(d.mac)
    if d.personal and cat != "personal" and not (d.open_ports):
        cat = "personal"

    d.category = cat
    d.brand = brand or (vendor.split()[0] if vendor and "unknown" not in vendor.lower() else None)
    d.confidence = conf or "Low"
    # try to pull a model token from hostname (e.g. UDMPROSE, CBS250)
    if not d.model and d.hostname:
        for tok in d.hostname.replace("-", " ").split():
            if tok.isupper() and len(tok) >= 4 and any(c.isdigit() for c in tok) == False and tok.isalpha():
                d.model = tok
                break


def classify_all(devices: list[Device]) -> None:
    for d in devices:
        classify(d)
