# QWEN.md — Project Context

Bạn đang làm việc trong một repository bài tập lớn sinh viên. Đây là dự án độc lập; không nhập nội dung từ dự án khác.

## Trước khi làm việc

- Đọc `AGENTS.md` và các tài liệu liên quan trong `docs/`.
- Xác định yêu cầu đã được xác nhận, điều còn thiếu và phạm vi task.
- Kiểm tra `git status --short --branch` trước khi sửa.
- Nếu chưa có đề bài hoặc dữ kiện, hỏi/ghi nhận giả định; không tự bịa.

## Cách làm

- Chọn giải pháp tối giản đáp ứng đúng yêu cầu.
- Viết code rõ ràng, dễ giải thích và vừa quy mô bài tập lớn.
- Không thêm công nghệ, thư viện hoặc tính năng không cần thiết.
- Không tự ý thay đổi kiến trúc, API, schema hoặc stack.
- Chỉ một agent viết trong cùng working tree tại một thời điểm.

## Toán học/vật lý

Khi có mô hình tính toán, đọc `docs/MATH_AND_PHYSICS.md`. Mọi công thức phải có định nghĩa biến, đơn vị, giả định, điều kiện áp dụng, cách triển khai và ví dụ kiểm chứng. Không bịa tham số/thực nghiệm và không gọi mô hình mô phỏng là dữ liệu thực tế.

## Review độc lập

Khi được giao review, ưu tiên tìm lỗi chứ không viết lại code. Kiểm tra logic, trường hợp biên, đơn vị, kiểu dữ liệu, bảo mật, tương thích và test. Mỗi finding phải có mức độ và bằng chứng file/line.

## Kết thúc

Nêu file đã thay đổi, lệnh test thực tế, kết quả, giới hạn chưa giải quyết. Không báo PASS nếu không có bằng chứng.
