# DECISIONS — Nhật ký quyết định kỹ thuật

Ghi các quyết định có ảnh hưởng đến kiến trúc, dữ liệu, API, stack hoặc cách kiểm thử.

## DEC-001 — Chọn kiến trúc City OS đầy đủ, chạy local bằng dữ liệu tổng hợp

- Ngày: 2026-12-04
- Trạng thái: Superseded by DEC-003
- Bối cảnh: Tài liệu backend phân biệt sản phẩm BTL độc lập (tầng B) và City OS đầy đủ (tầng C); mã hiện tại là prototype local Python/SQLite. Người dùng yêu cầu các tính năng City OS theo bộ tài liệu, xác nhận chạy local với dữ liệu tổng hợp, và chọn City OS đầy đủ làm kiến trúc đích.
- Quyết định: Dùng tầng City OS theo `HANOI_CITY_OS_BACKEND.md`, `01_SYSTEM_ARCHITECTURE.md`, `03_TECHNICAL_SPECS.md` và `PLAN.md`; triển khai theo pha/gate. Chỉ dùng dữ liệu tổng hợp, giữ nhãn U/VERIFY-BEFORE-USE, không tuyên bố hiệu chuẩn thực địa hoặc điều khiển hạ tầng thật.
- Phương án khác: Tầng BTL Express/TypeScript + MongoDB + Vite; giữ nguyên prototype Python/SQLite.
- Lý do: Phù hợp lựa chọn “toàn bộ đặc tả City OS” đã được người dùng xác nhận; các phương án kia có phạm vi sản phẩm khác.
- Hệ quả/đánh đổi: Đây là tái kiến trúc nhiều pha, không phải một bản vá nhỏ. Cần xác minh phiên bản, Docker, dữ liệu và các giá trị U theo cổng trước khi tuyên bố hoàn tất; prototype hiện có phải được giữ đến khi đường thay thế qua kiểm thử hồi quy.
- Người xác nhận: Người dùng.

## DEC-002 — Dùng bộ đặc tả hiện có làm baseline, giữ nguyên các điểm U

- Ngày: 2026-12-04
- Trạng thái: Superseded by DEC-003 for the application stack; U/VERIFY-BEFORE-USE constraints remain active for model parameters and data.
- Bối cảnh: Người dùng yêu cầu triển khai đầy đủ theo các pha. Các tài liệu kiến trúc/kỹ thuật hiện có vẫn đánh dấu Draft-for-approval và nhiều tham số cần VERIFY-BEFORE-USE. Môi trường hiện thiếu Docker/Compose và Node.js đang không khớp dòng mục tiêu.
- Quyết định: Dùng các tài liệu đặc tả hiện có (`01_SYSTEM_ARCHITECTURE.md`, `02_MATH_AND_PHYSICS.md`, `03_TECHNICAL_SPECS.md`, `PLAN.md` và tài liệu dự án liên quan) làm baseline triển khai. Mọi giá trị U vẫn chưa xác minh, không tự chuyển thành giá trị vận hành hoặc tuyên bố hiệu chuẩn. Ưu tiên phần tài liệu/khung offline trong lúc Docker chưa sẵn sàng; tiếp tục triển khai Compose và xác minh hạ tầng khi Docker/Compose khả dụng.
- Phương án khác: Chờ rà soát toàn bộ đặc tả trước mọi công việc; hoặc triển khai ngay các giá trị U và kiểm thử hạ tầng bằng giả lập.
- Lý do: Cho phép tiến hành các phần không phụ thuộc hạ tầng nhưng vẫn giữ tính trung thực của bằng chứng và các cổng P0–P13.
- Hệ quả/đánh đổi: Quyết định này không đóng băng các tham số chưa xác minh, không bỏ qua gate, không phê duyệt nguồn dữ liệu thật, và không xác nhận Docker/Node/database readiness. P0-DEV-01 và các công việc phụ thuộc tiếp tục mở cho tới khi bằng chứng toolchain có thật.
- Người xác nhận: Người dùng.

## DEC-003 — Thay lớp ứng dụng bằng Express/Vite, giữ lõi mô phỏng hiện có

- Ngày: 2026-12-04
- Trạng thái: Accepted
- Bối cảnh: Người dùng đổi yêu cầu: không dùng Docker; cần Express REST API, Vite/React Router, Context đăng nhập, Redux Toolkit, MongoDB/Mongoose tối thiểu ba collection có quan hệ và RBAC. Yêu cầu mới thay thế lựa chọn City OS đa dịch vụ trước đó nhưng không yêu cầu đổi nghiệp vụ mô phỏng giao thông–thủy văn.
- Quyết định: Dùng Express 5 + TypeScript cho REST API; Vite + React Router + React cho SPA; AuthContext giữ phiên đăng nhập và Redux Toolkit/RTK Query quản lý dữ liệu/trạng thái. MongoDB local dùng Mongoose; các collection `User`, `AuthSession`, `Scenario`, `SimulationRun`, `AuditEvent` có ObjectId references. Dùng phiên opaque lưu hash trong MongoDB với TTL, không thêm Redis khi Redis chưa chạy và MongoDB đã đáp ứng persistence. Giữ lõi CTM/Flood-lite/impact bằng Python; Express gọi qua endpoint loopback nội bộ có token ngẫu nhiên theo tiến trình. Không Docker.
- Phạm vi sản phẩm: Tiếp tục Hanoi City OS mô phỏng dữ liệu tổng hợp; không chuyển sang cổng phản ánh đô thị của đề xuất BTL riêng. Các tham số U/placeholder và giới hạn mô hình trong `MATH_AND_PHYSICS.md`/`02_MATH_AND_PHYSICS.md` vẫn phải hiển thị đúng; không tuyên bố hiệu chuẩn hoặc vận hành thật.
- Phương án khác: Thay cả lõi tính toán Python bằng JavaScript; thêm Redis dù dịch vụ chưa có; giữ Compose/City OS đầy đủ.
- Lý do: Đáp ứng các yêu cầu stack mới, tận dụng và bảo toàn thuật toán đã có kiểm thử đối chứng, không dùng Docker và không làm sai phạm vi dữ liệu tổng hợp.
- Hệ quả/đánh đổi: Đây là bản local full-stack, không phải hoàn tất các pha City OS P0–P13 hay production deployment. Redis, TLS, migrations/backup production và các mô-đun City OS đa dịch vụ vẫn ngoài phạm vi hiện tại.
- Người xác nhận: Người dùng.
