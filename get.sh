#!/usr/bin/env bash
# NetSurvey one-line installer.
#   curl -fsSL https://raw.githubusercontent.com/Adam2370/netsurvey/main/get.sh | sudo bash
set -euo pipefail

REPO="https://github.com/Adam2370/netsurvey.git"
DIR="${NETSURVEY_DIR:-/opt/netsurvey}"

echo "==> NetSurvey one-line installer"

if ! command -v git >/dev/null 2>&1; then
  echo "==> Installing git"
  apt-get update -y && apt-get install -y git
fi

if [ -d "$DIR/.git" ]; then
  echo "==> Updating existing checkout at $DIR"
  git -C "$DIR" pull --ff-only
else
  echo "==> Cloning into $DIR"
  git clone --depth 1 "$REPO" "$DIR"
fi

cd "$DIR"
chmod +x install.sh
./install.sh

echo
echo "==> NetSurvey installed. Run:  netsurvey"
