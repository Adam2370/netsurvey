"""Unit tests for collector parsers and the device merge logic (no hardware needed).

All addresses below are synthetic. MACs use the documentation range reserved by
RFC 7042 (00:00:5e:00:53:00-ff) or locally-administered values (02:..); IPs are
private RFC 1918 placeholders. Nothing here is from a real network.
"""
from netsurvey.collectors.arp import parse as arp_parse
from netsurvey.collectors.ports import parse as ports_parse
from netsurvey.collectors.mdns import parse as mdns_parse
from netsurvey.collectors.ssdp import classify
from netsurvey.models import Device, merge_devices, norm_mac


def test_norm_mac():
    assert norm_mac("00-00-5E-00-53-10") == "00:00:5e:00:53:10"
    assert norm_mac("not-a-mac") is None


def test_arp_parse():
    sample = (
        "192.168.50.1\t00:00:5e:00:53:a1\tExample Router\n"
        "192.168.50.20\t00:00:5e:00:53:b2\tExample Switch\n"
        "garbage line\n"
    )
    devs = arp_parse(sample)
    assert len(devs) == 2
    assert devs[0].mac == "00:00:5e:00:53:a1"
    assert "192.168.50.1" in devs[0].ips


def test_ports_parse():
    xml = """<nmaprun><host><status state="up"/>
      <address addr="192.168.50.63" addrtype="ipv4"/>
      <address addr="00:00:5e:00:53:c3" addrtype="mac" vendor="Star Micronics"/>
      <ports><port protocol="tcp" portid="9100"><state state="open"/>
        <service name="jetdirect"/></port>
      <port protocol="tcp" portid="80"><state state="open"/>
        <service name="http" product="GoAhead"/></port></ports></host></nmaprun>"""
    devs = ports_parse(xml)
    assert len(devs) == 1
    d = devs[0]
    assert d.mac == "00:00:5e:00:53:c3"
    assert d.vendor == "Star Micronics"
    assert d.open_ports == {80, 9100}


def test_mdns_parse():
    line = "=;eth0;IPv4;Media Player;_googlecast._tcp;local;chromecast.local;192.168.50.135;8009;txt"
    devs = mdns_parse(line)
    assert devs and devs[0].device_type == "media"
    assert "192.168.50.135" in devs[0].ips


def test_ssdp_classify():
    assert classify("Hikvision NVR", "urn:camera") == "camera"
    assert classify("Roku", "urn:dial") == "media"


def test_merge_by_mac_then_ip():
    a = Device(mac="00:00:5e:00:53:d1", ips={"10.0.0.5"}, sources={"arp"})
    b = Device(ips={"10.0.0.5"}, open_ports={80}, sources={"ports"})
    c = Device(mac="00:00:5e:00:53:d1", hostname="printer", sources={"mdns"})
    merged = merge_devices([a, b, c])
    assert len(merged) == 1
    m = merged[0]
    assert m.open_ports == {80}
    assert m.hostname == "printer"
    assert m.sources == {"arp", "ports", "mdns"}


# ---- enrichment: classification + findings ----
from netsurvey.enrich.classify import classify as dev_classify, is_locally_administered
from netsurvey.report.findings import build_findings


def _d(**kw):
    return Device(**kw)


def test_classify_categories():
    gw = _d(mac="00:00:5e:00:53:01", ips={"192.168.50.1"}, vendor="Ubiquiti Inc",
            hostname="lab-gateway", open_ports={80, 443})
    dev_classify(gw); assert gw.category == "network" and gw.confidence == "High"

    printer = _d(mac="00:00:5e:00:53:02", ips={"192.168.50.63"}, vendor="Star Micronics",
                 open_ports={9100, 515, 80})
    dev_classify(printer); assert printer.category == "printer"

    cam = _d(ips={"10.0.0.5"}, vendor="Hikvision", open_ports={554, 80})
    dev_classify(cam); assert cam.category == "camera"

    phone = _d(mac="02:00:00:00:00:11", ips={"10.0.0.9"}, vendor="Apple")
    dev_classify(phone); assert phone.personal is True and phone.category == "personal"


def test_locally_administered():
    assert is_locally_administered("02:00:00:00:00:11") is True   # bit 0x02 set
    assert is_locally_administered("00:00:5e:00:53:01") is False


def test_findings_plain_http_and_unknown():
    p = _d(ips={"192.168.50.63"}, vendor="Star Micronics", open_ports={80, 9100}); dev_classify(p)
    u = _d(mac="00:00:5e:00:53:09", ips={"192.168.50.50"}, open_ports=set()); dev_classify(u)
    fs = build_findings([p, u], {"subnets": ["192.168.50.0/24"], "wan": {}})
    titles = [f["title"] for f in fs]
    assert any("plain HTTP" in t for t in titles)
    assert any("Unidentified" in t for t in titles)
    assert fs[0]["severity"] == "High"  # sorted, high first
