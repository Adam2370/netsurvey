"""Switch/router inventory via snmpwalk (sysDescr) when a community is set."""
from __future__ import annotations

import os

from . import Collector, register
from ..models import Device
from ..util import run


@register
class SnmpCollector(Collector):
    name = "snmp"
    layer = "infra"

    def available(self, caps):
        if not caps.tools.get("snmpwalk", False):
            return False, "snmpwalk not installed"
        if not os.environ.get("NETSURVEY_SNMP_COMMUNITY"):
            return False, "no NETSURVEY_SNMP_COMMUNITY set"
        return True, ""

    async def collect(self, ctx) -> list[Device]:
        community = os.environ.get("NETSURVEY_SNMP_COMMUNITY", "public")
        targets = os.environ.get("NETSURVEY_SNMP_TARGETS", "").split(",")
        devices: list[Device] = []
        for ip in filter(None, (t.strip() for t in targets)):
            rc, out, _ = await run(
                ["snmpwalk", "-v2c", "-c", community, "-On", ip,
                 "1.3.6.1.2.1.1.1.0"],  # sysDescr
                timeout=20,
            )
            descr = out.split("STRING:", 1)[1].strip() if "STRING:" in out else ""
            if descr:
                devices.append(Device(
                    ips={ip}, device_type="switch", os=descr,
                    sources={"snmp"}, notes=["SNMP sysDescr"],
                ))
        return devices
