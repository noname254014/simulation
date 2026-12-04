# AGENTS.md

## 1. Giới thiệu dự án

Đây là một dự án bài tập lớn của sinh viên.

Mục tiêu là xây dựng một sản phẩm có thể chạy được, đáp ứng yêu cầu môn học, có cấu trúc rõ ràng và đủ khả năng để nhóm sinh viên hiểu, trình bày và bảo vệ.

Dự án này hoàn toàn độc lập với những dự án khác. Không tự động sử dụng lại kiến trúc, chức năng, tên module, dữ liệu hoặc yêu cầu từ các dự án trước đây.

Thông tin cụ thể về đề tài sẽ được bổ sung trong `README.md` hoặc tài liệu yêu cầu của dự án.

## 2. Nguyên tắc phát triển

- Ưu tiên hoàn thành đúng yêu cầu bài tập lớn.
- Chỉ xây dựng những chức năng thực sự cần thiết.
- Ưu tiên code đơn giản, dễ đọc và dễ giải thích.
- Không tự ý mở rộng phạm vi dự án.
- Không tạo kiến trúc quá phức tạp chỉ để thể hiện kỹ thuật.
- Mỗi chức năng cần có lý do tồn tại và cách kiểm tra.
- Ưu tiên giải pháp mà sinh viên có thể hiểu và tự sửa chữa.
- Các mô hình toán học và vật lý phải phục vụ trực tiếp cho bài toán của dự án.

## 3. Phong cách code

Code cần có phong cách của một dự án học tập được tổ chức nghiêm túc.

- Đặt tên biến, hàm và class rõ nghĩa.
- Sử dụng cấu trúc điều kiện, vòng lặp và hàm phù hợp.
- Không lạm dụng design pattern.
- Không chia một chức năng nhỏ thành quá nhiều file hoặc class.
- Không viết abstraction nếu chưa có nhu cầu thực tế.
- Không sử dụng kỹ thuật nâng cao khi cách đơn giản hơn đã đáp ứng yêu cầu.
- Không cố tình tạo lỗi hoặc viết code kém để giả lập sinh viên.

Code không cần hoàn hảo như sản phẩm thương mại, nhưng phải đúng, dễ đọc và có thể bảo trì.

## 4. Kiến trúc dự án

Chọn kiến trúc phù hợp với quy mô bài tập lớn.

- Tách giao diện, xử lý nghiệp vụ và dữ liệu khi cần thiết.
- Không tạo quá nhiều tầng kiến trúc.
- Không sử dụng microservices nếu dự án không có nhu cầu.
- Không thêm Docker, Kubernetes, Redis, message queue hoặc hệ thống phân tán nếu không cần thiết.
- Không thêm thư viện chỉ vì thư viện đó phổ biến.
- Ưu tiên công nghệ đã được yêu cầu trong đề bài hoặc nhóm đã lựa chọn.

Trước khi tạo cấu trúc thư mục, hãy giải thích ngắn gọn vai trò của các thư mục chính.

## 5. Toán học và vật lý

Đây là phần quan trọng khi dự án có các chức năng tính toán, mô phỏng, tối ưu hóa, phân tích dữ liệu hoặc mô hình hóa hiện tượng thực tế.

AI phải đọc và tuân thủ tài liệu `docs/MATH_AND_PHYSICS.md`.

Nguyên tắc bắt buộc:

- Xác định bài toán thực tế trước khi lựa chọn công thức.
- Không đưa công thức vào dự án chỉ để tăng độ phức tạp.
- Mọi công thức phải có ý nghĩa và liên hệ với một chức năng cụ thể.
- Giải thích ý nghĩa từng biến và đơn vị đo.
- Nêu rõ giả định, điều kiện áp dụng và giới hạn của mô hình.
- Phân biệt công thức lý thuyết, mô hình gần đúng và thuật toán tính toán.
- Không trình bày kết quả mô phỏng như kết quả thực nghiệm thực tế.
- Không bịa nguồn tham khảo, hệ số vật lý hoặc kết quả kiểm chứng.

Khi phát triển một mô hình toán học hoặc vật lý, cần thực hiện theo trình tự:

1. Mô tả vấn đề cần giải quyết.
2. Xác định đầu vào, đầu ra và biến trạng thái.
3. Nêu các giả định.
4. Xây dựng công thức hoặc mô hình.
5. Giải thích cách tính toán.
6. Triển khai thành code.
7. Kiểm tra bằng ví dụ hoặc trường hợp kiểm thử.
8. Ghi rõ sai số và giới hạn nếu có.

Không bắt buộc phải sử dụng mô hình vật lý trong các dự án không có yếu tố vật lý thực sự.

## 6. Quy trình làm việc của AI

Trước khi sửa code:

1. Đọc `README.md` và tài liệu yêu cầu.
2. Kiểm tra cấu trúc thư mục và công nghệ đang sử dụng.
3. Xác định chức năng cần thực hiện.
4. Đề xuất cách làm đơn giản nhất đáp ứng yêu cầu.
5. Với chức năng tính toán hoặc mô phỏng, đọc `docs/MATH_AND_PHYSICS.md`.
6. Chỉ bắt đầu sửa code sau khi hiểu phạm vi task.

Khi thực hiện task:

- Chỉ sửa những file cần thiết.
- Không tự ý viết lại toàn bộ dự án.
- Không xóa chức năng đang hoạt động nếu chưa có lý do.
- Không thay đổi công nghệ hoặc cấu trúc lớn mà chưa báo cáo.
- Không tự tạo yêu cầu mới.
- Nếu thiếu thông tin quan trọng, hãy hỏi hoặc ghi rõ giả định.

## 7. Quy tắc phối hợp nhiều AI

### Codex — Phân tích và lập kế hoạch

- Đọc và phân tích yêu cầu.
- Đề xuất kiến trúc phù hợp.
- Chia dự án thành các task nhỏ.
- Với bài toán tính toán, đề xuất mô hình và kiểm tra cơ sở toán học trước khi giao triển khai.
- Xác định thứ tự phụ thuộc giữa các task.
- Không tự ý sửa code khi đang được giao nhiệm vụ phân tích.

### Cursor — Phát triển chức năng

- Thực hiện task đã được giao.
- Triển khai công thức và thuật toán đã được xác định.
- Không tự ý thay đổi giả định hoặc mô hình toán học.
- Báo cáo file đã sửa và cách kiểm tra.
- Giải thích những phần code quan trọng.

### Qwen — Kiểm tra và phản biện

- Review code do AI khác tạo.
- Kiểm tra lỗi logic và trường hợp biên.
- Kiểm tra công thức, đơn vị và điều kiện áp dụng.
- Đối chiếu kết quả code với kết quả tính toán độc lập khi có thể.
- Phân biệt lỗi toán học, lỗi lập trình và sai số mô phỏng.
- Đề xuất cách sửa đơn giản, dễ hiểu.
- Không tự ý sửa cùng file với agent đang phát triển.

### Copilot — Hỗ trợ lập trình

- Hỗ trợ viết code, test và sửa lỗi nhỏ.
- Hỗ trợ triển khai những phép tính đã được xác định.
- Không tự ý thay đổi mô hình toán học hoặc kiến trúc.
- Tuân thủ các quy tắc trong file này.

## 8. Quy tắc Git

- Mỗi task nên có commit riêng.
- Tên commit ngắn gọn, mô tả đúng nội dung.
- Không commit file chứa mật khẩu, API key hoặc thông tin cá nhân.
- Không tự ý force push.
- Không ghi đè branch của người khác.
- Trước khi sửa code, kiểm tra `git status`.
- Không commit khi chưa kiểm tra những file đã thay đổi.

## 9. Kiểm tra chất lượng

Sau mỗi chức năng:

- Kiểm tra chức năng có chạy được không.
- Kiểm tra các trường hợp nhập sai.
- Kiểm tra lỗi thường gặp.
- Chạy test hoặc build nếu dự án có cấu hình.
- Với chức năng tính toán, kiểm tra thêm trường hợp biên và kết quả chuẩn.
- Không tuyên bố đã test nếu chưa thực sự chạy test.

Nếu chưa thể kiểm tra, hãy ghi rõ phần nào chưa được kiểm tra và lý do.

## 10. Tài liệu và báo cáo

Tài liệu cần phản ánh đúng sản phẩm thực tế.

- Không viết chức năng chưa tồn tại như thể đã hoàn thành.
- Không tự tạo kết quả kiểm thử.
- Không bịa số liệu hiệu năng.
- Không mô tả kiến trúc phức tạp hơn code thực tế.
- Viết giải thích bằng ngôn ngữ dễ hiểu với sinh viên.
- Ưu tiên sơ đồ đơn giản, ví dụ cụ thể và mô tả luồng hoạt động.
- Các công thức toán học phải được giải thích bằng lời.
- Khi sử dụng mô hình vật lý, cần nêu giả định và phạm vi áp dụng.

## 11. Tiêu chí hoàn thành task

Một task chỉ được xem là hoàn thành khi:

- Đáp ứng yêu cầu đã giao.
- Code có thể đọc và hiểu được.
- Không làm hỏng chức năng hiện có.
- Đã kiểm tra trong khả năng cho phép.
- Có báo cáo ngắn về thay đổi.

Báo cáo cuối task cần gồm:

1. Đã làm gì.
2. Những file đã thay đổi.
3. Công thức hoặc thuật toán đã sử dụng, nếu có.
4. Cách chạy hoặc kiểm tra.
5. Kết quả kiểm tra.
6. Những vấn đề còn tồn tại.

## 12. Nguyên tắc cuối cùng

Hãy xây dựng một bài tập lớn có chất lượng tốt, nhưng vẫn phù hợp với quy mô và khả năng của sinh viên.

Không chạy theo sự phức tạp. Không tạo ra những chức năng không cần thiết. Không che giấu những hạn chế của dự án.

Ưu tiên hàng đầu là:

**Đúng yêu cầu, có cơ sở khoa học, chạy được, dễ hiểu và có thể tự trình bày.**