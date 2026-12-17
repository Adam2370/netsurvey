"""netsurvey command-line interface (with interactive menu)."""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from pathlib import Path

from . import __version__
from .orchestrator import run_scan
from .store import Store
from .util import detect_capabilities, user_base

DEFAULT_OUT = str(user_base() / "netsurvey-out")

# ---------------------------------------------------------------- colors / banner
_NO_COLOR = bool(os.environ.get("NO_COLOR")) or not sys.stdout.isatty()


def c(txt: str, code: str) -> str:
    return txt if _NO_COLOR else f"\033[{code}m{txt}\033[0m"


def green(t): return c(t, "38;5;42")
def dim(t): return c(t, "2")
def bold(t): return c(t, "1")
def amber(t): return c(t, "38;5;214")


BANNER = r"""
  _   _      _   ____
 | \ | | ___| |_/ ___| _   _ _ ____   _____ _   _
 |  \| |/ _ \ __\___ \| | | | '__\ \ / / _ \ | | |
 | |\  |  __/ |_ ___) | |_| | |   \ V /  __/ |_| |
 |_| \_|\___|\__|____/ \__,_|_|    \_/ \___|\__, |
                                            |___/
"""


def _is_root() -> bool:
    return hasattr(os, "geteuid") and os.geteuid() == 0


def print_banner() -> None:
    print(green(BANNER))
    print("   " + bold("Network + IoT + RF site survey") + dim("   v" + __version__))
    print("   " + dim("by ") + amber("Hassana Adamou"))
    if not _is_root():
        print("   " + dim("tip: run with `sudo` for OS detection + raw-socket scans"))
    print()


# ---------------------------------------------------------------- shared printers
def _print_rows(rows: list[dict]) -> None:
    print(f"\n{bold(str(len(rows)))} device(s)\n")
    print(bold(f"{'IP':<16}{'MAC':<19}{'VENDOR':<22}{'TYPE':<10}HOST"))
    print(dim("-" * 85))
    for d in rows:
        ip = (d.get("ips") or [""])[0]
        print(f"{ip:<16}{(d.get('mac') or ''):<19}{(d.get('vendor') or '')[:21]:<22}"
              f"{(d.get('device_type') or ''):<10}{d.get('hostname') or ''}")
    print()


def _latest_pdf(out_dir: str = DEFAULT_OUT) -> Path | None:
    out = Path(out_dir).expanduser()
    for name in ("netsurvey-report.pdf", "netsurvey-report.html"):
        p = out / name
        if p.exists():
            return p
    return None


# ---------------------------------------------------------------- commands
def _do_scan(verb: str, *, out: str = DEFAULT_OUT, profile: str = "standard",
             subnet=None, iface=None, lab=False, client=None, site=None,
             want_json=True, want_report=True) -> int:
    report = asyncio.run(run_scan(
        verb, subnets=[subnet] if subnet else None,
        profile=profile, lab=lab, iface=iface,
    ))
    if client or site:
        report.meta["client"], report.meta["site"] = client, site

    scan_id = Store().save_scan(report.devices, report.meta)
    _print_rows([d.to_row() for d in report.devices])

    sp = report.meta.get("speed") or {}
    if sp.get("download_mbps"):
        print(dim(f"WAN speed: {sp['download_mbps']} / {sp['upload_mbps']} Mbps"))
    if want_json:
        from .report.json_report import write_json
        print("JSON :", green(write_json(report, out)))
    if want_report:
        from .report.pdf import write_pdf
        print("PDF  :", green(write_pdf(report, out)))
    print(dim(f"scan #{scan_id} stored in ~/.netsurvey/netsurvey.db"))
    return 0


def cmd_scan(args) -> int:
    return _do_scan(args.verb, out=args.out, profile=args.profile, subnet=args.subnet,
                    iface=args.iface, lab=args.lab, client=args.client, site=args.site,
                    want_json=args.json, want_report=not args.no_report)


def cmd_doctor(_args) -> int:
    caps = detect_capabilities()
    print(bold("\nHardware"))
    print("  Interfaces :", ", ".join(caps.interfaces) or "none")
    for label, val in [("Wi-Fi monitor", caps.wifi_monitor), ("Bluetooth", caps.bluetooth),
                       ("Zigbee", caps.zigbee), ("Z-Wave", caps.zwave), ("SDR", caps.sdr)]:
        mark = green("yes") if val else dim("no")
        print(f"  {label:<13}: {mark}")
    print(bold("\nTools"))
    for t, ok in sorted(caps.tools.items()):
        print(f"  {green('OK ') if ok else dim('-- ')} {t}")
    print()
    return 0


def cmd_show(_args) -> int:
    store = Store()
    sid = store.last_scan_id()
    if not sid:
        print(dim("no scans yet — run a scan first"))
        return 1
    _print_rows(list(store.load_devices(sid).values()))
    return 0


def cmd_diff(_args) -> int:
    store = Store()
    new_id = store.last_scan_id()
    if not new_id:
        print(dim("no scans yet"))
        return 1
    d = store.diff(new_id, store.last_scan_id(before=new_id))
    print(f"{green('+ added')}   : {len(d['added'])}")
    print(f"{amber('~ changed')} : {len(d['changed'])}")
    print(f"{dim('- removed')} : {len(d['removed'])}")
    for x in d["added"]:
        print("  +", (x.get("ips") or [""])[0], x.get("vendor") or "", x.get("device_type") or "")
    for x in d["removed"]:
        print("  -", (x.get("ips") or [""])[0], x.get("vendor") or "")
    return 0


def cmd_open(args) -> int:
    pdf = _latest_pdf(getattr(args, "out", DEFAULT_OUT))
    if not pdf:
        print(dim("no report yet — run a scan first"))
        return 1
    size = pdf.stat().st_size
    print("Report :", green(str(pdf)), dim(f"({size // 1024} KB)"))
    if os.environ.get("DISPLAY") and _try_xdg(pdf):
        print(dim("opened in your PDF viewer"))
    else:
        host = os.uname().nodename if hasattr(os, "uname") else "hasking"
        print(dim("headless server — copy it to your machine with:"))
        print(f"   scp {host}:{pdf} .")
    return 0


def _try_xdg(path: Path) -> bool:
    try:
        import subprocess
        subprocess.Popen(["xdg-open", str(path)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:  # noqa: BLE001
        return False


def _local_ipv4s() -> list[str]:
    """Reachable IPv4s for the dashboard, skipping loopback and virtual bridges."""
    from .util import have, run_sync
    skip = ("docker", "br-", "veth", "virbr", "lo")
    real, virt = [], []
    if have("ip"):
        for line in run_sync(["ip", "-o", "-4", "addr", "show"]).splitlines():
            parts = line.split()
            if len(parts) < 4:
                continue
            ifname = parts[1]
            ip = next((t.split("/")[0] for t in parts if "/" in t and t.count(".") == 3), None)
            if not ip or ip.startswith("127."):
                continue
            (virt if ifname.startswith(skip) else real).append(ip)
    return real or virt   # prefer real NICs; fall back to whatever we found


def cmd_web(args) -> int:
    from .web.app import serve
    ips = _local_ipv4s() or ["<this-host>"]
    print(green("dashboard is live — open one of these from your browser:"))
    for ip in ips:
        print("   " + green(f"http://{ip}:{args.port}"))
    print(dim("   (0.0.0.0 just means 'all interfaces' — don't type that in a browser)"))
    print(dim("   Ctrl+C to stop"))
    serve(host=args.host, port=args.port)
    return 0


def cmd_authorize(args) -> int:
    import datetime as dt
    meta = {"client": args.client, "site": args.site,
            "contract_ref": args.contract, "recorded": dt.datetime.now().isoformat()}
    p = Path("~/.netsurvey/authorize.json").expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(meta, indent=2))
    print("recorded job metadata ->", green(str(p)))
    return 0


# ---------------------------------------------------------------- interactive menu
MENU = [
    ("1", "Full scan        (IP + services + topology)", lambda: _do_scan("all", out=DEFAULT_OUT)),
    ("2", "Quick scan       (fast IP sweep)", lambda: _do_scan("quick", out=DEFAULT_OUT)),
    ("3", "Doctor           (hardware + tools)", lambda: cmd_doctor(None)),
    ("4", "View last scan   (text table)", lambda: cmd_show(None)),
    ("5", "Open last report (PDF)", lambda: cmd_open(argparse.Namespace(out=DEFAULT_OUT))),
    ("6", "Diff             (changes since last)", lambda: cmd_diff(None)),
    ("7", "Web dashboard", lambda: cmd_web(argparse.Namespace(host="0.0.0.0", port=8787))),
]
ALIASES = {
    "scan": MENU[0][2], "all": MENU[0][2], "full": MENU[0][2],
    "quick": MENU[1][2], "doctor": MENU[2][2], "hw": MENU[2][2],
    "show": MENU[3][2], "view": MENU[3][2], "last": MENU[3][2],
    "open": MENU[4][2], "report": MENU[4][2], "pdf": MENU[4][2],
    "diff": MENU[5][2], "web": MENU[6][2],
}


def interactive() -> int:
    print_banner()
    while True:
        print(bold("What do you want to do?"))
        for key, label, _ in MENU:
            print(f"  {green(key)}  {label}")
        print(f"  {green('q')}  Quit")
        try:
            choice = input(green("\nnetsurvey> ")).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if choice in ("q", "quit", "exit"):
            return 0
        action = None
        for key, _, fn in MENU:
            if choice == key:
                action = fn
                break
        action = action or ALIASES.get(choice)
        if not action:
            print(amber(f"  '{choice}' not recognised — pick a number or type scan/doctor/open/diff/web/q\n"))
            continue
        try:
            action()
        except KeyboardInterrupt:
            print(dim("\n(stopped)"))
        print()


# ---------------------------------------------------------------- argparse
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="netsurvey", description="Network + IoT + RF site-survey appliance")
    p.add_argument("--version", action="version", version=f"netsurvey {__version__}")
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("scan", help="run a scan")
    s.add_argument("verb", choices=["all", "quick", "ip", "wifi", "security", "infra"])
    s.add_argument("--subnet"); s.add_argument("--iface")
    s.add_argument("--profile", default="standard", choices=["quick", "standard", "deep"])
    s.add_argument("--lab", action="store_true")
    s.add_argument("--out", default=DEFAULT_OUT)
    s.add_argument("--json", action="store_true", default=True)
    s.add_argument("--no-report", action="store_true")
    s.add_argument("--client"); s.add_argument("--site")
    s.set_defaults(func=cmd_scan)

    sub.add_parser("doctor", help="show detected hardware + tools").set_defaults(func=cmd_doctor)
    sub.add_parser("show", help="print the last scan as a table").set_defaults(func=cmd_show)
    sub.add_parser("diff", help="changes since previous scan").set_defaults(func=cmd_diff)

    o = sub.add_parser("open", help="locate / open the last PDF report")
    o.add_argument("--out", default=DEFAULT_OUT)
    o.set_defaults(func=cmd_open)

    w = sub.add_parser("web", help="launch dashboard")
    w.add_argument("--host", default="0.0.0.0"); w.add_argument("--port", type=int, default=8787)
    w.set_defaults(func=cmd_web)

    a = sub.add_parser("authorize", help="record job metadata (never blocks scans)")
    a.add_argument("--client", required=True); a.add_argument("--site", required=True)
    a.add_argument("--contract")
    a.set_defaults(func=cmd_authorize)
    return p


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    # keep the terminal clean: WeasyPrint/fontTools/PIL are very chatty at INFO
    for noisy in ("weasyprint", "fontTools", "fontTools.subset", "fontTools.ttLib", "PIL"):
        logging.getLogger(noisy).setLevel(logging.ERROR)
    argv = sys.argv[1:] if argv is None else argv
    if not argv:                       # bare `netsurvey` -> interactive menu
        return interactive()
    args = build_parser().parse_args(argv)
    if getattr(args, "lab", False):
        if input("Enable ACTIVE/offensive modules? type YES: ").strip() != "YES":
            print("lab mode declined; continuing passive")
            args.lab = False
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
