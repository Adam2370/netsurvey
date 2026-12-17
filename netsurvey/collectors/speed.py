"""WAN speed test via M-Lab ndt7.

Pure-Python client over websockets (same measurement platform the Windows
edition used) so no external binary is required. Falls back to the `ndt7-client`
binary if websockets is unavailable. Result lands in scan meta["speed"].
"""
from __future__ import annotations

import json
import time
import urllib.request

from . import Collector, register
from ..models import Device
from ..util import have, run

LAST_RESULT: dict = {}
LOCATE = "https://locate.measurementlab.net/v2/nearest/ndt/ndt7"
SUBPROTO = "net.measurementlab.ndt.v7"
DURATION = 10.0


def _locate() -> dict | None:
    try:
        req = urllib.request.Request(LOCATE, headers={"User-Agent": "netsurvey"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode())
        results = data.get("results") or []
        if results:
            return {"urls": results[0]["urls"], "machine": results[0].get("machine")}
    except Exception:  # noqa: BLE001
        return None
    return None


async def _measure(urls: dict) -> dict:
    import websockets  # local import so the package installs without it

    out: dict = {}
    # download: count application bytes received over the elapsed window
    dl_url = urls.get("wss:///ndt/v7/download") or urls.get("ws:///ndt/v7/download")
    if dl_url:
        try:
            async with websockets.connect(dl_url, subprotocols=[SUBPROTO],
                                          max_size=None, open_timeout=8) as ws:
                start = time.time(); total = 0
                while time.time() - start < DURATION:
                    msg = await ws.recv()
                    total += len(msg) if isinstance(msg, (bytes, bytearray)) else len(msg.encode())
                elapsed = time.time() - start
                out["download_mbps"] = round(total * 8 / elapsed / 1e6, 1)
        except Exception:  # noqa: BLE001
            pass
    # upload: send fixed-size binary messages as fast as possible
    ul_url = urls.get("wss:///ndt/v7/upload") or urls.get("ws:///ndt/v7/upload")
    if ul_url:
        try:
            async with websockets.connect(ul_url, subprotocols=[SUBPROTO],
                                          max_size=None, open_timeout=8) as ws:
                payload = b"\x00" * (1 << 16)
                start = time.time(); total = 0
                while time.time() - start < DURATION:
                    await ws.send(payload)
                    total += len(payload)
                elapsed = time.time() - start
                out["upload_mbps"] = round(total * 8 / elapsed / 1e6, 1)
        except Exception:  # noqa: BLE001
            pass
    return out


async def _via_binary() -> dict:
    rc, o, _ = await run(["ndt7-client", "-format", "json", "-quiet"], timeout=90)
    try:
        data = json.loads(o.strip().splitlines()[-1]) if o.strip() else {}
        return {"download_mbps": round(data.get("Download", {}).get("Value", 0), 1),
                "upload_mbps": round(data.get("Upload", {}).get("Value", 0), 1)}
    except Exception:  # noqa: BLE001
        return {}


@register
class SpeedCollector(Collector):
    name = "speed"
    layer = "perf"

    def available(self, caps):
        try:
            import websockets  # noqa: F401
            return True, ""
        except Exception:  # noqa: BLE001
            return (caps.tools.get("ndt7-client", False), "no websockets lib and no ndt7-client")

    async def collect(self, ctx) -> list[Device]:
        global LAST_RESULT
        if ctx.profile == "quick":
            return []
        try:
            import websockets  # noqa: F401
            loc = await __import__("asyncio").to_thread(_locate)
            if loc:
                res = await _measure(loc["urls"])
                res["server"] = loc.get("machine")
                LAST_RESULT = res
        except Exception:  # noqa: BLE001
            LAST_RESULT = await _via_binary()
        if not LAST_RESULT:
            LAST_RESULT = await _via_binary()
        return []
