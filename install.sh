#!/usr/bin/env bash
# NetSurvey one-shot installer for Debian/Ubuntu (incl. Raspberry Pi OS).
# Installs the external scan tools, then the netsurvey Python package.
set -euo pipefail

echo "==> NetSurvey installer"

if [[ "$(uname -s)" != "Linux" ]]; then
  echo "This installer targets Debian/Ubuntu Linux (server or Raspberry Pi)." >&2
  exit 1
fi

SUDO=""
[[ $EUID -ne 0 ]] && SUDO="sudo"

APT_TOOLS=(
  arp-scan nmap fping avahi-utils nbtscan snmp lldpd tshark tcpdump
  traceroute iputils-ping iproute2 usbutils python3-pip python3-venv
  # weasyprint system deps:
  libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0 libffi-dev
)

if command -v apt-get >/dev/null 2>&1; then
  echo "==> Installing scan tools via apt"
  $SUDO apt-get update -y
  $SUDO apt-get install -y "${APT_TOOLS[@]}" || \
    echo "   (some apt packages missing; those collectors will auto-skip)"
else
  echo "   apt-get not found; install the scan tools manually (see README)."
fi

echo "==> Installing the netsurvey package"
PIP="pip3"
if $PIP install --help 2>&1 | grep -q break-system-packages; then
  PIPFLAGS="--break-system-packages"
else
  PIPFLAGS=""
fi

# Ubuntu/Debian ship some pure-Python deps (e.g. typing_extensions) as distro
# packages that pip cannot uninstall ("no RECORD file"). Install pip-managed
# copies into /usr/local FIRST so the main install never needs to uninstall them.
$SUDO $PIP install $PIPFLAGS -U --ignore-installed typing_extensions || true

$SUDO $PIP install $PIPFLAGS ".[all]"

echo
echo "==> Done. Try:"
echo "   netsurvey doctor          # see what hardware/tools were detected"
echo "   sudo netsurvey scan all   # full survey (sudo gives richer nmap/OS data)"
echo "   netsurvey web             # dashboard on http://<host>:8787"
