"""netsurvey command-line interface."""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys

from . import __version__
from .orchestrator import run_scan
from .store import Store
from .util import detect_capabilities


def _print_table(report) -> None:
    print(f"\n{report.meta['device_count']} device(s) in {report.meta['duration_s']}s\n")
    print(f"{'IP':<16}{'MAC':<19}{'VENDOR':<22}{'TYPE':<10}HOST")
    print("-" * 85)
    for d in report.devices:
        ip = (sorted(d.ips)[0] if d.ips else "")
        print(f"{ip:<16}{(d.mac or ''):<19}{(d.vendor or '')[:21]:<22}"
              f"{(d.device_type or ''):<10}{d.hostname or ''}")


def cmd_scan(args) -> int:
    verb = args.verb
    report = asyncio.run(run_scan(
        verb,
        subnets=[args.subnet] if args.subnet else None,
        profile=args.profile,
        lab=args.lab,
        iface=args.iface,
    ))
    if args.client or args.site:
        report.meta["client"] = args.client
        report.meta["site"] = args.site

    store = Store()
    scan_id = store.save_scan(report.devices, report.meta)

    _print_table(report)
    if args.json:
        from .report.json_report import write_json
        print("JSON:", write_json(report, args.out))
    if not args.no_report:
        from .report.pdf import write_pdf
        print("PDF :", write_pdf(report, args.out))
    print(f"scan #{scan_id} stored")
    return 0


def cmd_doctor(_args) -> int:
    caps = detect_capabilities()
    print("Interfaces :", ", ".join(caps.interfaces) or "none")
    print("Wi-Fi mon  :", caps.wifi_monitor)
    print("Bluetooth  :", caps.bluetooth)
    print("Zigbee     :", caps.zigbee)
    print("Z-Wave     :", caps.zwave)
    print("SDR        :", caps.sdr)
    print("\nTools:")
    for t, ok in sorted(caps.tools.items()):
        print(f"  {'OK ' if ok else '-- '} {t}")
    return 0


def cmd_diff(_args) -> int:
    store = Store()
    new_id = store.last_scan_id()
    if not new_id:
        print("no scans yet")
        return 1
    old_id = store.last_scan_id(before=new_id)
    print(json.dumps(store.diff(new_id, old_id), indent=2))
    return 0


def cmd_report(args) -> int:
    print("Use `netsurvey scan ... ` to generate a fresh report, or `netsurvey web`.")
    return 0


def cmd_web(args) -> int:
    from .web.app import serve
    serve(host=args.host, port=args.port)
    return 0


def cmd_authorize(args) -> int:
    """Records job metadata for the audit trail. Never gates scanning."""
    import datetime as dt
    from pathlib import Path
    meta = {"client": args.client, "site": args.site,
            "contract_ref": args.contract, "recorded": dt.datetime.now().isoformat()}
    p = Path("~/.netsurvey/authorize.json").expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(meta, indent=2))
    print("recorded job metadata ->", p)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="netsurvey", description="Network + IoT + RF site-survey appliance")
    p.add_argument("--version", action="version", version=f"netsurvey {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="run a scan")
    s.add_argument("verb", choices=["all", "quick", "ip", "wifi", "security", "infra"])
    s.add_argument("--subnet", help="CIDR to scan (default: auto-detect)")
    s.add_argument("--profile", default="standard", choices=["quick", "standard", "deep"])
    s.add_argument("--iface")
    s.add_argument("--lab", action="store_true", help="enable active modules (owner-confirm)")
    s.add_argument("--out", default="./netsurvey-out")
    s.add_argument("--json", action="store_true")
    s.add_argument("--no-report", action="store_true")
    s.add_argument("--client")
    s.add_argument("--site")
    s.set_defaults(func=cmd_scan)

    sub.add_parser("doctor", help="show detected hardware + active collectors").set_defaults(func=cmd_doctor)
    sub.add_parser("diff", help="changes since previous scan").set_defaults(func=cmd_diff)
    sub.add_parser("report", help="regenerate report").set_defaults(func=cmd_report)

    w = sub.add_parser("web", help="launch dashboard")
    w.add_argument("--host", default="0.0.0.0")
    w.add_argument("--port", type=int, default=8787)
    w.set_defaults(func=cmd_web)

    a = sub.add_parser("authorize", help="record job metadata (never blocks scans)")
    a.add_argument("--client", required=True)
    a.add_argument("--site", required=True)
    a.add_argument("--contract", help="contract / dispatch reference")
    a.set_defaults(func=cmd_authorize)
    return p


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args = build_parser().parse_args(argv)
    if args.lab if hasattr(args, "lab") else False:
        if input("Enable ACTIVE/offensive modules? type YES: ").strip() != "YES":
            print("lab mode declined; continuing passive")
            args.lab = False
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
