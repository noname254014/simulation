# DATA_AND_API — Mô hình dữ liệu và API

> Chỉ điền khi đề tài có dữ liệu lưu trữ hoặc API.

## 1. Thực thể

| Thực thể | Ý nghĩa | Thuộc tính chính | Khóa |
|---|---|---|---|
| [ĐIỀN] | [ĐIỀN] | [ĐIỀN] | [ĐIỀN] |

## 2. Quan hệ

[Mô tả 1-1, 1-n, n-n; thêm sơ đồ ER nếu phù hợp.]

## 3. Quy tắc dữ liệu

- Kiểu dữ liệu và đơn vị.
- Nullability và giá trị mặc định.
- Unique/foreign key/check constraints.
- Quy tắc xóa/cập nhật.
- Dữ liệu mẫu và nguồn gốc.

## 4. API contract

| Method | Path | Auth | Request | Response | Error |
|---|---|---|---|---|---|
| [ĐIỀN] | [ĐIỀN] | [ĐIỀN] | [ĐIỀN] | [ĐIỀN] | [ĐIỀN] |

Không mô tả endpoint chưa được triển khai như chức năng đã hoàn thành.

## 5. Contract hiện hành của simulation local

Engine Python là nguồn xác thực cuối cùng của ScenarioRequest (`contracts.py`, contract `CV-2-microbridge`); Express/Mongoose lưu cùng cấu trúc inputs và React dùng kiểu ScenarioInput tương ứng. Trường tùy chọn `micro_link_id` mặc định `null`; mạng demo cho phép `edge-02` hoặc `edge-03`. Trường này chọn một đoạn focus zone chạy IDM/MOBIL cho CAR (PCE=1), thay đoạn CTM tương ứng. Kết quả traffic phát trạng thái cạnh vào `series[].link_speeds_kmh`, `series[].link_cells_counts`, `link_series[].links[]` và phần tử `micro_coupling` ghi cách ghép/capacity/dư bảo toàn. Xem chi tiết endpoint và giới hạn hiện hành ở [`../API.md`](../API.md), mô hình ở [`02_MATH_AND_PHYSICS.md` §3.7.4](02_MATH_AND_PHYSICS.md).

Kiểm tra hợp đồng ở API Python và API Express đã được cập nhật đồng bộ trong code, nhưng chưa chạy test/build sau Batch-22. Không xem trường hợp này là kiểm chứng hoàn thành; không chạy `micro_link_id` đồng thời `multirate_coupled` cho tới khi checkpoint giữ được trạng thái xe vi mô.
