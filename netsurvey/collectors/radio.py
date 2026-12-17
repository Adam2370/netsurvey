"""Radio-layer collectors (Wi-Fi, BLE, Zigbee, Z-Wave, sub-GHz SDR).

These are registered so `doctor` always lists them, but they self-skip when the
USB radio is absent. When you plug the hardware into the Pi they activate with
no code change. Passive by default; active modes are --lab only.
"""
from __future__ import annotations

from . import Collector, register
from ..models import Device
from ..util import run


@register
class WifiCollector(Collector):
    name = "wifi"
    layer = "radio"
    needs_hw = True

    def available(self, caps):
        return (caps.wifi_monitor, "no Wi-Fi monitor-mode adapter detected")

    async def collect(self, ctx) -> list[Device]:
        # Passive AP/client enumeration via `iw`/kismet goes here (Phase 3).
        return []


@register
class BleCollector(Collector):
    name = "ble"
    layer = "radio"
    needs_hw = True

    def available(self, caps):
        return (caps.bluetooth, "no Bluetooth/BLE adapter detected")

    async def collect(self, ctx) -> list[Device]:
        devices: list[Device] = []
        # Short passive BLE scan via bluetoothctl (safe, read-only).
        rc, out, _ = await run(["bluetoothctl", "--timeout", "8", "scan", "on"], timeout=15)
        for line in out.splitlines():
            if "Device" in line:
                parts = line.split()
                for i, tok in enumerate(parts):
                    if tok == "Device" and i + 1 < len(parts):
                        name = " ".join(parts[i + 2:]) or None
                        devices.append(Device(
                            device_type="ble",
                            hostname=name,
                            sources={"ble"},
                            notes=[f"BLE {parts[i + 1]}"],
                        ))
        return devices


@register
class ZigbeeCollector(Collector):
    name = "zigbee"
    layer = "radio"
    needs_hw = True

    def available(self, caps):
        return (caps.zigbee, "no Zigbee dongle detected")

    async def collect(self, ctx) -> list[Device]:
        return []  # Phase 3: whsniff / zigbee2mqtt passive capture


@register
class ZwaveCollector(Collector):
    name = "zwave"
    layer = "radio"
    needs_hw = True

    def available(self, caps):
        return (caps.zwave, "no Z-Wave stick detected")

    async def collect(self, ctx) -> list[Device]:
        return []  # Phase 3: Z-Wave JS passive


@register
class SdrCollector(Collector):
    name = "subghz"
    layer = "radio"
    needs_hw = True

    def available(self, caps):
        return (caps.sdr, "no RTL-SDR detected")

    async def collect(self, ctx) -> list[Device]:
        return []  # Phase 3: rtl_433 sub-GHz sensors/remotes
