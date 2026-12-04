# PROJECT BRIEF — Mô tả đề tài

> Trạng thái: Phạm vi và kiến trúc đích đã được người dùng xác nhận ngày 2026-12-04.

## 1. Thông tin chung

- Tên đề tài: Hanoi City OS
- Môn học: [ĐIỀN]
- Giảng viên: [ĐIỀN nếu cần]
- Nhóm/lớp: [ĐIỀN]
- Thời hạn: [ĐIỀN]
- Repository: [ĐIỀN]

## 2. Bối cảnh và vấn đề

Xây dựng một ứng dụng digital twin chạy cục bộ để mô phỏng và so sánh các kịch bản đô thị. Phiên bản hiện tại dùng mạng đường, mưa và lưu vực tổng hợp; kết quả chỉ phục vụ minh họa, không đại diện cho điều kiện vận hành thực tế tại Hà Nội.

## 3. Mục tiêu tổng quát

Triển khai Hanoi City OS theo kiến trúc City OS đầy đủ trong bộ tài liệu dự án, theo từng pha và cổng nghiệm thu; ưu tiên vòng lặp Scenario → Simulation → Metrics → Intervention → Simulation có thể tái lập.

## 4. Mục tiêu cụ thể

1. Hoàn thiện giao diện web, backend, middleware, hợp đồng API và lưu trữ dữ liệu theo kiến trúc đích.
2. Triển khai các mô hình và tính năng trong phạm vi các pha của `PLAN.md`, đối chiếu công thức và bất biến trong `02_MATH_AND_PHYSICS.md`.
3. Chỉ dùng dữ liệu tổng hợp, chạy local; công bố rõ giả định, provenance, giới hạn và trạng thái kiểm chứng.

## 5. Người dùng và tình huống sử dụng

| Người dùng | Nhu cầu | Tình huống |
|---|---|---|
| Viewer | Xem kịch bản và kết quả | Đăng nhập, xem bản đồ/dashboard và báo cáo |
| Analyst | Tạo và chạy kịch bản | Sửa tham số, chạy mô phỏng, so sánh và replay |
| Planner | Duyệt phương án | Xem can thiệp và báo cáo có provenance |
| Admin | Vận hành hệ thống | Xem trạng thái dịch vụ, audit và công cụ vận hành |

## 6. Phạm vi

### In scope

- Các pha City OS được định nghĩa trong `docs/project-guide/PLAN.md`, triển khai tuần tự theo các gate; dữ liệu đầu vào của bản local là dữ liệu tổng hợp.
- Web shell, API, middleware xác thực/phân quyền, lưu trữ bền vững, mô phỏng, báo cáo và kiểm thử tích hợp theo yêu cầu đã xác nhận.

### Out of scope

- Điều khiển hạ tầng đô thị thật hoặc dùng kết quả làm khuyến nghị vận hành.
- Dùng dữ liệu cá nhân hoặc dữ liệu vận hành Hà Nội chưa được cung cấp/cấp phép.
- Tuyên bố hiệu chuẩn, kiểm định thực địa, production-readiness hoặc gate đã đạt khi chưa có bằng chứng.
- Tier 3 và các nội dung được tài liệu dự án đánh dấu không xây.

## 7. Ràng buộc

- Ràng buộc từ đề bài: Chưa được cung cấp; cần bổ sung thông tin môn học/nhóm nếu cần cho hồ sơ học thuật.
- Công nghệ bắt buộc: Người dùng chọn kiến trúc City OS đầy đủ theo `HANOI_CITY_OS_BACKEND.md`; phiên bản cụ thể theo `03_TECHNICAL_SPECS.md`.
- Thời gian/nhân lực: Chưa được cung cấp.
- Hạ tầng/kinh phí: Chạy local với dữ liệu tổng hợp; Docker hiện chưa khả dụng trên môi trường kiểm tra.

## 8. Tiêu chí thành công

- Mỗi pha chỉ được đánh dấu hoàn thành khi test/gate được nêu trong `PLAN.md` có bằng chứng chạy thực tế.
- Cùng code hash, dataset hash và seed phải replay xác định trong phạm vi nền tảng được đặc tả.
- Mọi dữ liệu tổng hợp và tham số chưa kiểm chứng phải được gắn nhãn; không tuyên bố kết quả là dữ liệu thật.

## 9. Giả định và câu hỏi mở

| Nội dung | Loại | Cách xác nhận | Trạng thái |
|---|---|---|---|
| Môn học, giảng viên, nhóm và hạn nộp | Câu hỏi mở | Người dùng/nhóm | Mở |
| Nguồn và giấy phép dữ liệu thật | Ngoài phạm vi hiện tại; chỉ dùng dữ liệu tổng hợp | Người dùng đã xác nhận chế độ synthetic-local | Đã xác nhận |
| Kiến trúc đích | Quyết định | Người dùng đã chọn City OS đầy đủ, không chọn tầng BTL độc lập | Đã xác nhận |
| Tham số/ngưỡng mang nhãn U trong bộ đặc tả | Câu hỏi mở; giữ cờ VERIFY-BEFORE-USE cho tới khi có bằng chứng | `02_MATH_AND_PHYSICS.md`, `03_TECHNICAL_SPECS.md`, `07_REQUIREMENTS_AND_ACCEPTANCE (1).md` | Mở |
