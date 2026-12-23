# hanoi-live-city — gói tài liệu giai đoạn "Thành phố sống"

Thư mục này gom **tài liệu và bằng chứng** của giai đoạn Hanoi Live City (nhánh `feat/hanoi-live-city`) vào một chỗ để dễ tìm.
Đây là **bản sao**; nguồn chuẩn nằm ở `docs/` và được đồng bộ bằng `bash hanoi-live-city/sync.sh`. Không sửa tay các tệp ở đây.
Mã nguồn **không** nhân đôi: xem bảng "Mã nguồn" bên dưới.

## Tài liệu

| Tệp | Nội dung |
|---|---|
| [`ROADMAP_RESEARCH.md`](ROADMAP_RESEARCH.md) | 23 giới hạn (L1–L23), khoảng trống nghiên cứu, 17 bài arXiv đã mở trang tóm tắt, đề xuất R1–R12, lộ trình P0–P4 |
| [`HANDOFF_LIVE_CITY.md`](HANDOFF_LIVE_CITY.md) | Bàn giao giữa các phiên: bảng tiến độ, lệnh chạy, nhật ký phiên, việc kế tiếp |
| [`report/HANOI_LIVE_REPORT.md`](report/HANOI_LIVE_REPORT.md) | Báo cáo chi tiết từng tệp / hàm / mã (Markdown) |
| [`report/HANOI_LIVE_REPORT.html`](report/HANOI_LIVE_REPORT.html) | Cùng báo cáo, một tệp HTML tự chứa, có sơ đồ phóng to được (tải về rồi mở bằng trình duyệt) |
| [`report/diagrams/`](report/diagrams) | 11 sơ đồ (nguồn Mermaid `.mmd` và `.svg`) |
| [`report/evidence/`](report/evidence) | Kết quả chạy thật: tsc, build, test TS, pytest, parity NN, quét gió, kiểm tra giao diện + 6 ảnh chụp |

## Mã nguồn (đường dẫn chuẩn, không nằm trong thư mục này)

| Thành phần | Đường dẫn |
|---|---|
| Động cơ thành phố sống (TypeScript) | `frontend/web/src/lib/hanoiLive/` |
| Giao diện React + trang `/hanoi-live` | `frontend/web/src/` và `frontend/web/live.html` |
| Công cụ kiểm thử / huấn luyện NN | `frontend/web/tools/` |
| Trọng số NN đã huấn luyện | `frontend/web/public/city/orchestrator_weights.json` |
| Proxy khóa API cho AI ngoài | `frontend/web/scripts/ai-proxy.mjs` |
| Bộ sinh báo cáo | `scripts/report/` |
| Lõi Python (87+ mô-đun, 1770 test) | `simulation-core/` |

## Chạy lại

```bash
npm ci
cd frontend/web
../../node_modules/.bin/tsc -p tsconfig.app.json --noEmit && ../../node_modules/.bin/tsc -p tsconfig.node.json --noEmit
../../node_modules/.bin/vite build
../../node_modules/.bin/tsx tools/scn_test.ts        # tương tự env_test, ai_test, nn_test
cd ../.. && python3 -m pytest simulation-core -q
bash scripts/report/collect_evidence.sh              # thu bằng chứng
python3 scripts/report/build_report.py               # dựng lại báo cáo
bash hanoi-live-city/sync.sh                         # cập nhật bản sao ở thư mục này
```

## Lưu ý trung thực

Thành phố, địa hình và mọi hằng số vật lý/hành vi là **tổng hợp, chưa hiệu chỉnh/xác thực** với số liệu Hà Nội thật; xem `ROADMAP_RESEARCH.md` §2 để biết đầy đủ giới hạn.
