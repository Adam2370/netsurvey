# Licensing model

NetSurvey's own code is **MIT** (see `LICENSE`). It is a thin orchestrator that *shells
out* to external tools; it does **not** bundle or link their code into this source tree.

That keeps this repository permissively licensed while still using powerful GPL/AGPL
tools at runtime, which are installed by the system package manager (`install.sh`) or the
official Docker base image.

| Tool | Installed by | License (as of writing) | Used for |
|---|---|---|---|
| arp-scan | apt | GPL-3.0 | L2 discovery |
| nmap | apt | NPSL (Nmap Public Source License) | ports/services/OS |
| fping | apt | BSD-like | live-host sweep |
| avahi-utils | apt | LGPL-2.1 | mDNS/zeroconf |
| nbtscan | apt | GPL-2.0 | NetBIOS names |
| net-snmp (snmpwalk) | apt | BSD-like | switch/router inventory |
| lldpd (lldpctl) | apt | ISC | neighbor/switch-port |
| tshark / tcpdump | apt | GPL-2.0 / BSD | capture/decode |
| rtl_433, rtl-sdr | apt (Phase 3) | GPL-2.0 | sub-GHz RF |

Bundled Python dependencies are all permissive (MIT/BSD/Apache): `jinja2`, `fastapi`,
`uvicorn`, and optionally `weasyprint` (BSD) and `manuf` (Apache-2.0/GPL dual — used as an
installed dependency, not vendored).

If you redistribute a NetSurvey Docker image, note that it *contains* GPL/NPSL binaries;
distribute per those tools' terms. This repository's source does not.
