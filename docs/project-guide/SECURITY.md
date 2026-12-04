# SECURITY — Quy tắc bảo mật tối thiểu

- Không đưa API key, token, mật khẩu, private key hoặc cookie vào Git.
- Dùng `.env.example` chỉ chứa tên biến và giá trị giả; `.env` phải nằm trong `.gitignore`.
- Validate dữ liệu ở biên hệ thống; không tin dữ liệu từ client hoặc file upload.
- Dùng parameterized queries/ORM đúng cách; không ghép SQL từ input người dùng.
- Kiểm tra quyền truy cập ở backend, không chỉ ẩn nút trên giao diện.
- Không log mật khẩu, token hoặc dữ liệu nhạy cảm.
- Không tắt CORS/auth/permission để chữa lỗi tạm thời.
- Kiểm tra license và nguồn gốc dependency trước khi thêm.
- Agent không được gửi nội dung bí mật tới dịch vụ ngoài nếu chưa được người dùng cho phép.
- Không chạy script tải về từ Internet mà chưa đọc nội dung và hiểu tác động.

## Kiểm tra trước khi push

- `git status --short`
- `git diff --check`
- Kiểm tra `.env`, file key, database và file dump.
- Xem toàn bộ staged diff.
