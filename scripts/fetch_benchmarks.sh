#!/usr/bin/env bash
# Download public verification benchmarks that must not be committed (their terms: academic research only).
set -euo pipefail
dest="$(cd "$(dirname "$0")/.." && pwd)/simulation-core/tests/data/external"
[ -f "$dest/SiouxFalls/SiouxFalls_net.tntp" ] && { echo "benchmarks already present"; exit 0; }
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
git clone -q --depth 1 --filter=blob:none --sparse https://github.com/bstabler/TransportationNetworks "$tmp/tn"
git -C "$tmp/tn" sparse-checkout set SiouxFalls
mkdir -p "$dest"
cp -r "$tmp/tn/SiouxFalls" "$dest/"
echo "Sioux Falls -> $dest/SiouxFalls (Transportation Networks for Research, github.com/bstabler/TransportationNetworks)"
