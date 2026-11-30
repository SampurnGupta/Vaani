#!/usr/bin/env sh
set -eu

# Search for accidental secret patterns excluding .env.example and .git
if grep -rnIn -E "(sk-[A-Za-z0-9_-]{10,}|AC[0-9a-f]{32}|api[_-]?key\s*=\s*['\"][^'\"]{8,})" \
  --exclude-dir=.git \
  --exclude-dir=.venv \
  --exclude-dir=venv \
  --exclude-dir=__pycache__ \
  --exclude=.env.example \
  --exclude=check_secrets.sh \
  .; then
  echo "ERROR: Potential secret detected!"
  exit 1
fi

echo "Secrets check clean."
