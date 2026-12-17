# NetSurvey

**A single-command network, IoT, and RF site-survey appliance for Linux and the Raspberry Pi.**

```bash
netsurvey scan all
```

One command discovers everything reachable at a site, normalizes it into one device
table, and produces a client-ready PDF, JSON, and a live web dashboard. It is built
to run headless on a Raspberry Pi you carry to a site, and on any Ubuntu/Debian server.

> Status: **Phase 1 (core)** — IP discovery, service/IoT discovery, topology, reporting,
> and the web dashboard. The radio layers (Wi-Fi / BLE / Zigbee / Z-Wave / sub-GHz SDR)
> are wired in and **auto-activate when you plug the USB radios in** — no code change.

## Why

Most "network scanners" only sweep one IP subnet. A real site has far more: IP cameras
that hide from ARP, Chromecasts and printers on mDNS, UPnP media boxes, smart-home gear
on Zigbee and Z-Wave, and sub-GHz remotes and sensors. NetSurvey runs a fleet of
collectors in parallel, each wrapping a best-in-class tool, and merges their output into
a single picture keyed by device identity.

## Design principles

- **One command, zero manual steps.** Plug in, run, get a PDF.
- **Hardware-aware.** Every collector declares what it needs. Missing a USB radio or a
  binary means that collector is *skipped with a note*, never an error. `scan all`
  succeeds on a bare board with only Ethernet.
- **ARM-ready from day one.** Pure Python; multi-arch Docker image for amd64 and arm64.
- **Passive by default.** All RF is listen-only. Active/offensive modules are lab-only,
  behind `--lab` + an explicit confirmation.
- **Idempotent + baseline.** Every scan is stored; `netsurvey diff` shows what changed.
- **Clean licensing.** Only permissive code is bundled; GPL/AGPL tools (nmap, masscan,
  etc.) are installed by the system package manager and shelled out to.

## Install

Debian/Ubuntu or Raspberry Pi OS:

```bash
git clone https://github.com/Adam2370/netsurvey.git
cd netsurvey
./install.sh
```

Or with Docker (host networking is required for L2 discovery):

```bash
docker run --rm --net=host --privileged -v "$PWD/out:/out" \
  ghcr.io/adam2370/netsurvey scan all --out /out
```

## Usage

Run `netsurvey` with no arguments for an interactive menu (banner + numbered
options; pick a number or type `scan`, `doctor`, `open`, `diff`, `web`). Or use
the subcommands directly:

```bash
netsurvey                 # interactive menu
netsurvey doctor          # show detected interfaces/radios and which collectors are active
netsurvey scan all        # full survey: IP + services + topology (+ radios if present)
netsurvey scan quick      # fast IP-only sweep
sudo netsurvey scan all   # sudo gives nmap OS detection and raw-socket collectors
netsurvey scan all --subnet 192.168.1.0/24 --profile deep --json
netsurvey show            # reprint the last scan as a table
netsurvey diff            # changes since the previous scan
netsurvey open            # locate the last PDF (prints the scp line to copy it)
netsurvey web             # dashboard at http://<host>:8787
netsurvey authorize --client "West Grove Pizza" --site "Garden Grove" --contract WO-123
```

Outputs land in `./netsurvey-out/` (`netsurvey-report.pdf`, `netsurvey-scan.json`), and
every scan is stored in `~/.netsurvey/netsurvey.db`.

## Collector layers

| Layer | Collectors (Phase 1) | Needs |
|---|---|---|
| IP | arp-scan, fping, nmap | core |
| Service / IoT | mDNS (avahi), SSDP/UPnP | core |
| Infra / topology | LLDP, SNMP | core (SNMP needs a community) |
| Performance | ndt7 speed test | core |
| Radio | Wi-Fi, BLE, Zigbee, Z-Wave, sub-GHz | USB radio (auto-skip) |

## Roadmap

- **Phase 1 — core** ✅ IP + service + topology + reporting + web
- **Phase 2** — full UniFi / Meraki / FortiGate API topology, 24h performance monitoring
- **Phase 3** — radio layers (plug in the Pi gadgets)
- **Phase 4** — passive security checks, AI summaries, risk scoring, baseline diff export
- **Phase 5** — Pi image, Tailscale remote access, scheduled scans, kiosk UI

See [`docs/FIELD_GUIDE.md`](docs/FIELD_GUIDE.md) for running at a site and
[`LICENSE_NOTES.md`](LICENSE_NOTES.md) for the tool licensing model.

## License

MIT — see [`LICENSE`](LICENSE).
