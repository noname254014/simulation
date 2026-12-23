#!/usr/bin/env bash
# Đồng bộ bản sao tài liệu trong hanoi-live-city/ từ nguồn chuẩn trong docs/.
# Chạy từ gốc kho:  bash hanoi-live-city/sync.sh
set -euo pipefail
cd "$(dirname "$0")/.."
D=hanoi-live-city
rm -rf "$D/report" "$D/ROADMAP_RESEARCH.md" "$D/HANDOFF_LIVE_CITY.md"
mkdir -p "$D/report/diagrams" "$D/report/evidence"
cp docs/ROADMAP_RESEARCH.md docs/HANDOFF_LIVE_CITY.md "$D/"
cp docs/report/HANOI_LIVE_REPORT.md docs/report/HANOI_LIVE_REPORT.html "$D/report/"
cp docs/report/diagrams/*.svg docs/report/diagrams/*.mmd "$D/report/diagrams/"
cp docs/report/evidence/* "$D/report/evidence/"
echo "synced -> $D"
