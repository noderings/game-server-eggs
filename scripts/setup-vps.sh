#!/usr/bin/env bash
set -euo pipefail

# Bootstrap an Ubuntu 24.04 VPS for live-verifying Pelican & Pterodactyl game-server eggs.
if ! command -v docker >/dev/null 2>&1; then
  echo "Installing Docker Engine..."
  sudo apt-get update -qq
  sudo apt-get install -y -qq ca-certificates curl gnupg python3 git
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER" || true
fi

echo "Docker version: $(docker --version)"
echo "Running static schema + registry validation..."
python3 scripts/validate-eggs.py --check-images

echo "Starting live verification for priority game eggs..."
python3 scripts/verify-egg.py --priority --output verification-results.json
