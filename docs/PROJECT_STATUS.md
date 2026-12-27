# PROJECT_STATUS — trạng thái dự án (HUSIP / Hanoi City OS)

> Đọc file này đầu mỗi phiên. Cập nhật trước khi kết thúc phiên. Chỉ ghi "đã làm" khi đã chạy kiểm tra và xem kết quả.
> Cập nhật: **2026-12-27** (phiên: độ tin cậy số học của bộ giải ngập chạy trên trình duyệt).

## 1. Nhánh và commit

- Nhánh làm việc: **`fix/flood-numerics`**, tách từ `main` @ `d9a8d4e`. **Chưa gộp vào `main`** (chờ chủ kho duyệt).
- Commit mã và test: `d3f8da0`. Commit tài liệu nằm ngay sau nó (`git log main..fix/flood-numerics`).
- Các nhánh `archive/sim-src-2026-12`, `feat/hanoi-live-city`, `fix/section1-hanoi-live-city`, `fix/security-main` đã nằm trong lịch sử `main` (chưa xóa).

## 2. Việc đã làm: `frontend/web/src/lib/hanoiLive/environment/flood.ts`

Mỗi lỗi được tái hiện trước khi sửa (cùng bộ test chạy trên mã cũ).

| Lỗi | Trên mã cũ | Sau khi sửa |
|---|---|---|
| Công thức CFL một chiều (0,7·Δx/c) cho lưới hai chiều; bước con `min(còn lại, giới hạn)` tạo cặp bước dài–ngắn gây khuếch đại sóng | Nước tĩnh + gợn 1 mm, gọi bước 5–100 s: mặt nước lệch tới 3,1 m | ≤ 0,08 mm (đúng bằng gợn 1 mm lan ra) |
| Ô hồ không được tính trong `h_max` | Ô hồ lệch 4,5–11 m | ≤ 0,08 mm |
| Tối đa 50 bước con, phần còn lại của `dt` bị bỏ âm thầm | `step(600)` chỉ mô phỏng 22 % (464/2160 m³ mưa) | Đủ 600 s; `dt`/mưa không hợp lệ thì ném lỗi |
| Ô sông bị rút quá thể tích trong một bước con rồi bị kẹp về 0 trước khi hạch toán | Bước 100 s: hố nhận 40 091 m³, chỉ ghi 25 848 m³ (36 % sinh ra từ hư không) | Khớp đến 1e-9 |
| Nguồn điểm không được ghi vào lưu lượng vào | `massError()` = 200 | 7e-16 |
| Độ sâu và lưu lượng lưu Float32 | Sai số khối lượng tới 3,0e-3 (`env_test.ts`, mưa) | 1,3e-13; tốc độ không đổi (4,66 so với 4,67 ms/bước) |

Quy tắc mới: bước con ≤ `min(0,5 s, 0,7·Δx/√(2·g·h_max))`, các bước con trong một lần gọi **bằng nhau**.

**Ảnh hưởng đến hành vi:** thành phố sống gọi bước 0,5 s nên vẫn một bước con mỗi lần; kết quả kịch bản chỉ đổi ở mức làm tròn (`env_test`: thể tích lệch ≤ 4 m³ trên 144 761 m³; độ sâu lớn nhất và diện tích ngập in ra giống hệt).

## 3. Tệp thay đổi

- `frontend/web/src/lib/hanoiLive/environment/flood.ts`
- Mới: `frontend/web/tools/flood_numerics_test.ts`, `tools/make_flood_reference.py`, `tools/fixtures/flood_reference_python.json`
- `scripts/report/report_text.py` (công thức bước thời gian trong báo cáo §4.6)
- `docs/HANDOFF_LIVE_CITY.md` (+ bản sao `hanoi-live-city/` qua `sync.sh`), `docs/PROJECT_STATUS.md`

## 4. Kiểm thử đã chạy (27/12/2026)

| Lệnh | Kết quả |
|---|---|
| `tsx tools/flood_numerics_test.ts` | 12/12 đạt (~10 s). Trên mã cũ: 11/12 trượt (một số chỉ vì độ chính xác Float32) |
| `tsx tools/env_test.ts` | chạy xong, không lỗi; sai số khối lượng ≤ 1,3e-13 |
| `tsx tools/storm_test.ts` | chạy xong, không lỗi (in thống kê, không có ngưỡng đạt/trượt) |
| `tsx tools/scn_test.ts` / `nn_test.ts` / `ai_test.ts` | 12/12, 8/8, 10/10 đạt |
| `npm run typecheck` và `npm run build` (`@hcos/web`) | đạt |
| `python -m pytest -q` trong `simulation-core` | 1812 đạt (không sửa mã Python) |
| `tools/nn_parity.ts` | không chạy (cần file chuẩn sinh từ Python; không liên quan bộ giải ngập) |

## 5. Trạng thái khoa học

- **Kiểm chứng mã (verification), bộ giải ngập TS:** nước tĩnh; bảo toàn thể tích; hội tụ bậc hai trên nghiệm giải tích sóng đứng tuyến tính (bậc quan sát 2,03–2,04); khớp bộ giải Python chuẩn, RMSE 0,16 mm (ca ướt hoàn toàn, dưới tới hạn).
- **Thẩm định (validation) với quan trắc thật: chưa có.** **Hiệu chuẩn: chưa có.** DEM, sông, cống, trạm bơm là dữ liệu tổng hợp/giả định (nhãn U). Không được coi kết quả ngập là dự báo cho Hà Nội.

## 6. Lỗi và hạn chế còn tồn tại

1. **Sai đơn vị:** `environment.ts` đặt `pumpQ = drainMmH × 0,4`, lấy mm/h rồi dùng như m³/s.
2. **Hai bộ giải lệch nhau ở mặt trước ướt–khô.** Ca vỡ đập xuống đất khô, 120 s, TS bước 0,5 s: so với Python ở bước thời gian đã khớp (`cfl=0.25`) lệch RMSE 4,9 mm, lớn nhất 16 mm; so với Python mặc định (`cfl=0.7`) lệch tới 54 mm, phần lớn do bước thời gian (riêng Python đổi bước đã lệch 11 mm). Chưa tách nguyên nhân phần còn lại; TS có giới hạn Froude 0,8 và ngưỡng mặt 2 mm, Python không giới hạn, ngưỡng 1 mm.
3. Lược đồ tiến–lùi vẫn nhạy với bước không đều. Quy tắc bước con đã kiểm cho nhiều kiểu gọi, chưa chứng minh cho mọi kiểu.
4. Gọi `step()` với `dt` lớn chậm hơn trước (bước con ≤ 0,5 s, nhiều hơn khoảng 3 lần giới hạn CFL). Hiện không nơi nào gọi quá 0,5 s.
5. **Chưa có CI** (kho không có `.github/`): các test trên không tự chạy khi push/PR.
6. `run_id` của `simulation-core` chỉ băm các tệp trong `simulator._CODE_FILES`; đổi mô-đun khác hoặc mã TypeScript thì `run_id` không đổi.
7. `docs/report/` (bản 22/12) còn mô tả bước thời gian cũ cho tới khi dựng lại bằng `scripts/report/build_report.py` (cần sinh lại cả `evidence/`).
8. CSP mặc định của `helmet` (`backend/api/src/app.ts`) chặn lời gọi AI bên ngoài (ghi nhận từ đợt kiểm toán trước, chưa kiểm lại).

## 7. Việc dang dở

- **Làm lại giao diện web và bản đồ 3D** (yêu cầu ngày 27/12): mới khảo sát, **chưa sửa mã**. Nhánh cục bộ `feat/web-sa-ban` đang trùng `main`. Định hướng: phong cách "Sa bàn và Sử ký Thăng Long" (lộ trình §14–§15, gửi ngoài kho).

## 8. Ba việc ưu tiên tiếp theo

1. (#1) Sửa đơn vị công suất bơm: tham số riêng tính bằng m³/s (giữ mặc định 16 m³/s để hành vi không đổi), ghi nguồn/nhãn, thêm test thể tích bơm.
2. (#2) CI tối thiểu trong `.github/workflows/`: `npm ci`, typecheck, build, `flood_numerics_test.ts`, các test headless, `pytest`.
3. (#3) Thêm ca có đất khô vào test đối chiếu với Python (bước đã khớp) và quyết định có giữ giới hạn Froude của TS không.

## 9. Lệnh tiếp tục

```bash
git clone https://github.com/noname254014/simulation && cd simulation && git checkout fix/flood-numerics
npm ci
cd frontend/web
npx tsx tools/flood_numerics_test.ts
npx tsx tools/env_test.ts && npx tsx tools/scn_test.ts && npx tsx tools/nn_test.ts
npm run typecheck && npm run build
python3 tools/make_flood_reference.py        # chỉ khi cố ý đổi ca đối chiếu (sinh lại fixture)
cd ../../simulation-core && python3 -m pytest -q -p no:cacheprovider
```
