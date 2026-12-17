<div align="center">

<img src="netsurvey/report/assets/logo.png" alt="NetSurvey" width="140">

# NetSurvey

### One command. Every device on the network. A client-ready report.

A single-command **network, IoT and RF site-survey appliance** for Linux and the Raspberry Pi.
Walk into a site, run one command, and walk out with a professional PDF of everything on the network.

[![License: MIT](https://img.shields.io/badge/License-MIT-1d9e75.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.11%2B-13284a.svg)
![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20Raspberry%20Pi-13284a.svg)
![Arch](https://img.shields.io/badge/arch-amd64%20%7C%20arm64-13284a.svg)
![PRs welcome](https://img.shields.io/badge/PRs-welcome-1d9e75.svg)

```bash
netsurvey scan all
```

</div>

---

## Why I built it

I'm a network technician. Every new client site starts the same way: *what is actually on this network?*
Most scanners only sweep one IP range and miss half the room, the cameras that hide from ARP, the
Chromecasts and printers on mDNS, the UPnP media boxes, the smart-home gear on Zigbee and Z-Wave, the
sub-GHz remotes. I wanted one tool I could carry to a site on a Raspberry Pi, run with a single command,
and hand the owner a clean report.

NetSurvey is that tool. It runs a fleet of collectors in parallel, each wrapping a best-in-class utility,
and merges everything into one picture keyed by device identity, then writes a branded PDF, a JSON export,
and serves a live web dashboard.

> **This public, MIT-licensed edition is the Linux / Raspberry Pi version.** It is free to read, use, fork
> and learn from. It's the full, open core of the project.

---

## What it does

- **Finds everything, not just IP.** IP hosts, services and OS (arp-scan, fping, nmap), service & IoT
  discovery (mDNS/Bonjour, SSDP/UPnP, ONVIF), network topology (LLDP, SNMP), and, on the Pi, Wi-Fi, BLE,
  Zigbee, Z-Wave and sub-GHz RF.
- **Identifies and classifies** each device into a category (network, access point, camera, POS, printer,
  VoIP phone, TV, audio, IoT, server, personal) with a brand and a confidence level.
- **Measures the internet:** public IP, ASN/provider, reverse DNS, gateway + internet latency, traceroute
  path, and a real WAN speed test (M-Lab ndt7, pure-Python, no external binary).
- **Finds the problems:** a severity-ranked findings engine: plain-HTTP admin pages, management exposed to
  the LAN, Telnet/FTP, SMB/RDP/SQL exposed, self-signed certificates, no backup internet, unidentified and
  personal devices, flat (un-segmented) networks.
- **Produces a professional report:** a multi-section, branded PDF (executive summary, site summary,
  internet & speed, equipment inventory by category, findings & recommendations, limitations, sign-off),
  plus JSON and a live web dashboard with an interactive topology graph.
- **Keeps history:** every scan is stored; `netsurvey diff` shows exactly what changed since last time.

---

## Authorized use only

NetSurvey is built for networks you **own** or have **written permission** to assess. Scanning a network without authorization may be illegal in your country (for example, under computer-misuse and unauthorized-access laws). Before you run it:

- Only scan your own lab, or a network where the owner has given you explicit, written permission.
- Get authorization in writing before any client or third-party engagement.
- All radio features are passive by default; active modules require the `--lab` flag and must only be used on your own equipment.

NetSurvey does not store, upload, or transmit your results anywhere. Everything stays on the machine you run it on. You are solely responsible for how you use it. The software is provided under the MIT License, **as-is and without warranty**.

## Quick start

**One line** (Debian / Ubuntu / Raspberry Pi OS):

```bash
curl -fsSL https://raw.githubusercontent.com/Adam2370/netsurvey/main/get.sh | sudo bash
```

**Or clone and inspect first** (recommended for a security tool):

```bash
git clone https://github.com/Adam2370/netsurvey.git
cd netsurvey
./install.sh
```

**Or run it in Docker** (host networking is required for Layer-2 discovery):

```bash
docker run --rm --net=host --privileged -v "$PWD/out:/out" \
  ghcr.io/adam2370/netsurvey scan all --out /out
```

Then:

```bash
netsurvey            # interactive menu (banner + options)
sudo netsurvey scan all   # full survey, sudo adds OS detection + raw-socket scans
netsurvey web        # dashboard: run scans + download the report from your browser
```

---

## Usage

```bash
netsurvey                 # interactive menu, pick a number or type a command
netsurvey doctor          # show detected interfaces/radios and which collectors are active
netsurvey scan all        # full survey: IP + services + topology (+ radios if present)
netsurvey scan quick      # fast IP-only sweep
netsurvey scan all --subnet 192.168.1.0/24 --profile deep --json
netsurvey show            # reprint the last scan as a table
netsurvey diff            # changes since the previous scan
netsurvey open            # locate the last PDF (and the scp line to copy it off)
netsurvey web             # dashboard at http://<host>:8787
netsurvey authorize --client "Acme" --site "123 Main St" --contract WO-123
```

Outputs land in `~/netsurvey-out/` (`netsurvey-report.pdf`, `netsurvey-scan.json`); every scan is stored in
`~/.netsurvey/netsurvey.db`.

### The web dashboard

Run `netsurvey web` once and control everything from the browser: **Run full / quick scan** buttons, a live
status indicator, an interactive topology graph, the device table, and **Download PDF / JSON**. No terminal
needed after it's up.

---

## What it discovers

| Layer | Collectors | Needs |
|---|---|---|
| IP | arp-scan, fping, nmap | core |
| Service / IoT | mDNS (Avahi), SSDP/UPnP, ONVIF | core |
| Infrastructure | LLDP, SNMP | core |
| Internet / WAN | public IP, ASN, reverse DNS, latency, traceroute, M-Lab ndt7 speed | core |
| Radio | Wi-Fi, BLE, Zigbee, Z-Wave, sub-GHz (SDR) | USB radio (auto-skip) |

---

## Hardware (for the Raspberry Pi edition)

NetSurvey runs on any Linux box with only Ethernet. To carry it to a site and unlock the
radio collectors, this is the kit:

| Part | What it's for |
|---|---|
| Raspberry Pi 5 (8GB) | the appliance itself |
| Official 27W USB-C power supply | stable power for the Pi 5 |
| microSD card 64GB+ (A2) or an NVMe HAT + SSD | the OS and scan history |
| Case with active cooling | the Pi 5 runs warm under load |
| Alfa AWUS036ACM / AWUS036AXML | Wi-Fi monitor-mode adapter |
| Nordic nRF52840 USB dongle | BLE sniffing |
| Sonoff Zigbee 3.0 USB dongle (or CC2531) | Zigbee |
| Zooz ZST10 700 / Aeotec Z-Stick | Z-Wave |
| RTL-SDR Blog V4 | sub-GHz (433/868/915 MHz) |

> Buying links: _coming soon._ Some will be affiliate links, if you buy through them the
> project may earn a small commission at no extra cost to you.

## Design principles

- **One command, zero steps.** Plug in, run, get a PDF.
- **Hardware-aware.** Every collector declares what it needs. A missing tool or USB radio is *skipped with a
  note*, never an error, `scan all` succeeds on a bare board with only Ethernet, and the radio collectors
  light up automatically when you plug the hardware into a Pi.
- **ARM-ready from day one.** Pure Python; a multi-arch Docker image for amd64 and arm64.
- **Passive and read-only by default.** No settings changed, no logins used. Active/offensive modules are
  lab-only, behind an explicit `--lab` flag and confirmation.
- **Clean licensing.** Only permissive code is bundled; GPL/NPSL utilities (nmap, arp-scan, …) are installed
  by the system package manager and shelled out to, never vendored. See [`LICENSE_NOTES.md`](LICENSE_NOTES.md).

---

## Architecture

```
netsurvey (CLI / web)
      │
      ▼
 orchestrator (async)  ──► collectors/   one module per tool, hardware-aware, run in parallel
      │                    enrich/       OUI vendor, device classification, TLS probe
      │                    store/        SQLite history + diff engine
      ▼
 report/   WeasyPrint PDF + JSON        web/   FastAPI dashboard + Cytoscape topology
```

---

## Roadmap

- **Phase 1 (core)** ✅ IP + service + topology + internet + classification + findings + report + web dashboard
- **Phase 2:** full UniFi / Meraki / FortiGate API topology, 24h performance monitoring
- **Phase 3:** radio layers (plug the USB gadgets into the Pi)
- **Phase 4:** passive security checks, AI summaries, baseline diff export
- **Phase 5:** Raspberry Pi image, Tailscale remote access, scheduled scans, kiosk UI

---

## Screenshots

The interactive CLI, run `netsurvey` for a banner and menu, or use the subcommands directly.

<p align="center">
  <img src="docs/screenshots/cli.png" alt="NetSurvey interactive CLI" width="520">
</p>

---

## Support the project

If NetSurvey is useful to you, a ⭐ on the repo helps more than anything. If you'd like to
back development, sponsor links will be added here soon.

_Affiliate disclosure: the hardware section may contain Amazon affiliate links. As an Amazon
Associate the author earns from qualifying purchases, at no extra cost to you._

## Author

**Hassana Adamou:** Network Technician, building toward network security & NOC engineering.
[LinkedIn](https://www.linkedin.com/in/hassana-adamou) · [GitHub](https://github.com/Adam2370)

## License

[MIT](LICENSE), free to use, modify and distribute. If NetSurvey helps you, a ⭐ on the repo is appreciated.
