# MATH_AND_PHYSICS.md

# TÀI LIỆU QUY TẮC TOÁN HỌC VÀ VẬT LÝ

## 1. Mục đích

Tài liệu này quy định cách xây dựng, sử dụng, triển khai và kiểm chứng các mô hình toán học và vật lý trong dự án.

Mục tiêu không phải là sử dụng càng nhiều công thức càng tốt, mà là tạo ra cơ sở khoa học hợp lý cho các chức năng cần tính toán hoặc mô phỏng.

Mỗi mô hình phải trả lời được các câu hỏi:

- Bài toán thực tế là gì?
- Vì sao cần sử dụng mô hình này?
- Các biến đại diện cho đại lượng nào?
- Công thức được xây dựng từ đâu?
- Điều kiện áp dụng là gì?
- Kết quả được tính toán và kiểm chứng như thế nào?
- Mô hình có những giới hạn nào?

## 2. Nguyên tắc xây dựng mô hình

### 2.1. Bắt đầu từ bài toán thực tế

Không chọn công thức trước rồi cố gắng tìm chức năng để sử dụng công thức đó.

Quy trình đúng:

1. Xác định hiện tượng hoặc vấn đề cần xử lý.
2. Xác định thông tin đầu vào.
3. Xác định kết quả đầu ra.
4. Xác định các yếu tố ảnh hưởng.
5. Chọn phương pháp toán học hoặc vật lý phù hợp.
6. Xây dựng mô hình.
7. Chuyển mô hình thành thuật toán.
8. Kiểm tra kết quả.

### 2.2. Phân loại mô hình

Mỗi mô hình phải được xác định thuộc một hoặc nhiều loại sau:

| Loại mô hình | Mục đích |
|---|---|
| Mô hình đại số | Tính toán các đại lượng theo công thức |
| Mô hình hình học | Xử lý vị trí, khoảng cách, góc và hình dạng |
| Mô hình xác suất | Xử lý sự kiện không chắc chắn |
| Mô hình thống kê | Phân tích dữ liệu và xu hướng |
| Mô hình tối ưu hóa | Tìm phương án tốt nhất theo tiêu chí |
| Mô hình rời rạc | Xử lý trạng thái và sự kiện theo bước |
| Mô hình liên tục | Mô tả đại lượng biến đổi liên tục |
| Mô hình động lực học | Mô tả sự thay đổi trạng thái theo thời gian |
| Mô hình vật lý | Mô tả hiện tượng dựa trên các định luật vật lý |

Không cần sử dụng tất cả các loại mô hình trong một dự án.

### 2.3. Mức độ phức tạp

Ưu tiên ba cấp độ:

**Cấp 1 — Cơ bản**

Sử dụng công thức trực tiếp, điều kiện logic, thống kê đơn giản và thuật toán thông thường.

**Cấp 2 — Trung bình**

Sử dụng phương trình, mô hình xác suất, tối ưu hóa, phương pháp số hoặc mô phỏng có trạng thái.

**Cấp 3 — Nâng cao**

Sử dụng hệ phương trình vi phân, tối ưu hóa nhiều mục tiêu, mô hình vật lý nhiều yếu tố hoặc các phương pháp tính toán chuyên sâu.

Chỉ triển khai cấp độ cao hơn khi yêu cầu dự án thực sự cần thiết và nhóm có khả năng giải thích.

## 3. Quy tắc biểu diễn toán học

### 3.1. Ký hiệu

Mỗi công thức phải có bảng giải thích biến.

Ví dụ:

Công thức vận tốc trung bình:

v = s / t

| Ký hiệu | Ý nghĩa | Đơn vị |
|---|---|---|
| v | Vận tốc trung bình | m/s |
| s | Quãng đường | m |
| t | Thời gian | s |

Không sử dụng cùng một ký hiệu cho nhiều đại lượng khác nhau trong cùng một mô hình nếu có thể gây nhầm lẫn.

### 3.2. Đơn vị đo

Ưu tiên hệ đơn vị quốc tế SI.

Các đơn vị cơ bản thường gặp:

| Đại lượng | Đơn vị |
|---|---|
| Chiều dài | m |
| Khối lượng | kg |
| Thời gian | s |
| Nhiệt độ | K |
| Dòng điện | A |
| Lượng chất | mol |
| Cường độ sáng | cd |

Các đơn vị dẫn xuất:

| Đại lượng | Đơn vị |
|---|---|
| Vận tốc | m/s |
| Gia tốc | m/s² |
| Lực | N |
| Năng lượng | J |
| Công suất | W |
| Áp suất | Pa |
| Điện áp | V |
| Điện trở | Ω |
| Tần số | Hz |

Không được tùy tiện cộng hoặc so sánh những đại lượng có đơn vị khác nhau.

### 3.3. Kiểm tra thứ nguyên

Mỗi công thức vật lý phải được kiểm tra sự tương thích về thứ nguyên.

Ví dụ:

F = ma

Thứ nguyên của lực:

[F] = kg × m/s²

Do đó đơn vị của lực là Newton.

Nếu hai vế của phương trình không tương thích về thứ nguyên, phải kiểm tra lại công thức hoặc cách định nghĩa biến.

### 3.4. Ký hiệu và trình bày

- Sử dụng ký hiệu toán học nhất quán.
- Phân biệt biến, hằng số và tham số.
- Sử dụng chỉ số dưới khi có nhiều trạng thái hoặc thời điểm.
- Nêu rõ miền giá trị hợp lệ của biến.
- Nêu rõ điều kiện ban đầu và điều kiện biên khi cần thiết.

## 4. Các nhóm công cụ toán học

Các mục dưới đây là danh mục phương pháp có thể sử dụng tùy theo bài toán. Không bắt buộc sử dụng tất cả.

### 4.1. Đại số và hàm số

Phù hợp với các chức năng tính toán thông thường.

Ví dụ:

- Hàm tuyến tính.
- Hàm bậc hai.
- Hệ phương trình.
- Tỷ lệ và phần trăm.
- Phương trình có tham số.
- Hàm nhiều biến.

Ví dụ mô hình tuyến tính:

y = ax + b

Trong đó a và b là các tham số của mô hình.

Cần xác định rõ ý nghĩa thực tế của x và y, thay vì chỉ sử dụng công thức một cách hình thức.

### 4.2. Hình học và lượng giác

Có thể sử dụng cho:

- Khoảng cách giữa hai điểm.
- Góc và phương hướng.
- Vị trí trong không gian.
- Diện tích và thể tích.
- Chuyển đổi tọa độ.
- Giao nhau của các hình học.

Khoảng cách Euclid trong mặt phẳng:

d = √((x₂ - x₁)² + (y₂ - y₁)²)

Cần phân biệt khoảng cách hình học với khoảng cách di chuyển thực tế qua đường đi hoặc vật cản.

### 4.3. Đại số tuyến tính

Phù hợp với các bài toán sử dụng nhiều biến hoặc nhiều phương trình.

Các khái niệm có thể áp dụng:

- Vector.
- Ma trận.
- Phép nhân ma trận.
- Hệ phương trình tuyến tính.
- Định thức.
- Giá trị riêng và vector riêng khi thực sự cần.

Ví dụ biểu diễn hệ tuyến tính:

Ax = b

Trong đó:

- A là ma trận hệ số.
- x là vector các biến cần tìm.
- b là vector kết quả đã biết.

Không tự xây dựng thư viện đại số tuyến tính nếu thư viện có sẵn hoặc cách tính đơn giản đã đủ dùng.

### 4.4. Xác suất và thống kê

Phù hợp với dữ liệu không chắc chắn hoặc kết quả có tính ngẫu nhiên.

Các phương pháp cơ bản:

- Xác suất của một sự kiện.
- Xác suất có điều kiện.
- Biến ngẫu nhiên.
- Giá trị kỳ vọng.
- Phương sai.
- Độ lệch chuẩn.
- Phân phối xác suất.
- Trung bình và trung vị.
- Phân tích tương quan.

Ví dụ:

Giá trị trung bình:

x̄ = (x₁ + x₂ + ... + xₙ) / n

Phương sai của một tập dữ liệu:

σ² = Σ(xᵢ - μ)² / n

Trong đó μ là giá trị trung bình của tổng thể theo công thức đang sử dụng.

Khi tính thống kê trên mẫu, cần phân biệt phương sai tổng thể và phương sai mẫu.

Không được kết luận quan hệ nhân quả chỉ dựa trên tương quan.

### 4.5. Lý thuyết đồ thị

Có thể sử dụng khi bài toán liên quan đến:

- Các điểm và mối liên hệ.
- Đường đi.
- Kết nối.
- Mạng lưới.
- Phân nhóm.
- Tìm đường đi ngắn.
- Phân tích luồng.

Các thuật toán có thể cân nhắc:

- BFS.
- DFS.
- Dijkstra.
- Bellman-Ford.
- Floyd-Warshall.
- Minimum Spanning Tree.

Chỉ sử dụng thuật toán phù hợp với tính chất dữ liệu. Ví dụ, Dijkstra không phù hợp khi đồ thị có cạnh mang trọng số âm.

### 4.6. Tối ưu hóa

Phù hợp với bài toán cần lựa chọn phương án tốt nhất.

Một mô hình tối ưu hóa cơ bản gồm:

- Biến quyết định.
- Hàm mục tiêu.
- Các ràng buộc.
- Miền giá trị.
- Phương pháp tìm nghiệm.

Dạng tổng quát:

Minimize hoặc Maximize:

f(x)

Với các ràng buộc:

gᵢ(x) ≤ 0

hⱼ(x) = 0

Cần phân biệt:

- Nghiệm khả thi.
- Nghiệm tối ưu cục bộ.
- Nghiệm tối ưu toàn cục.

Không tuyên bố một phương án là tối ưu nếu thuật toán chỉ tìm được phương án tốt nhất trong một phạm vi hoặc theo một heuristic.

### 4.7. Phân tích sai số

Các kết quả tính toán có thể có sai số do dữ liệu đầu vào, giả định hoặc phương pháp số.

Sai số tuyệt đối:

E = |x_thực - x_tính|

Sai số tương đối:

E_r = |x_thực - x_tính| / |x_thực|

Khi giá trị tham chiếu bằng 0, không sử dụng sai số tương đối theo công thức trên mà phải chọn cách đánh giá phù hợp khác.

Một số chỉ số có thể dùng:

- MAE.
- MSE.
- RMSE.
- Sai số phần trăm khi mẫu số hợp lệ.

Không sử dụng một chỉ số duy nhất để khẳng định mọi khía cạnh của mô hình đều chính xác.

## 5. Các nhóm kiến thức vật lý

Chỉ lựa chọn nhóm kiến thức có liên quan trực tiếp đến đề tài.

### 5.1. Cơ học cổ điển

Phù hợp với chuyển động, lực, va chạm, vật thể và động lực học.

Các đại lượng cơ bản:

- Vị trí.
- Quãng đường.
- Độ dịch chuyển.
- Vận tốc.
- Gia tốc.
- Khối lượng.
- Lực.
- Động lượng.
- Năng lượng.

Chuyển động thẳng đều:

x = x₀ + vt

Chuyển động thẳng biến đổi đều:

v = v₀ + at

x = x₀ + v₀t + 1/2 at²

Định luật II Newton:

ΣF = ma

Động lượng:

p = mv

Động năng:

K = 1/2 mv²

Thế năng trọng trường gần mặt đất:

U = mgh

Cần ghi rõ đây là các công thức thuộc phạm vi áp dụng tương ứng, không được sử dụng công thức chuyển động thẳng cho một hệ chuyển động phức tạp mà không có giả định phù hợp.

### 5.2. Động học và mô phỏng chuyển động

Khi mô phỏng chuyển động, cần xác định:

- Hệ tọa độ.
- Vị trí ban đầu.
- Vận tốc ban đầu.
- Gia tốc.
- Hướng chuyển động.
- Vật cản và điều kiện biên.
- Bước thời gian của mô phỏng.

Phương pháp Euler cơ bản:

x(t + Δt) = x(t) + v(t)Δt

v(t + Δt) = v(t) + a(t)Δt

Phương pháp Euler bán ẩn:

v(t + Δt) = v(t) + a(t)Δt

x(t + Δt) = x(t) + v(t + Δt)Δt

Đây là các phương pháp gần đúng để tính trạng thái theo từng bước thời gian.

Không được nhầm kết quả mô phỏng số với nghiệm chính xác của phương trình vật lý.

### 5.3. Cơ học chất lỏng

Chỉ sử dụng khi dự án thực sự mô phỏng chất lỏng, dòng chảy hoặc áp suất.

Một số kiến thức cơ bản:

Áp suất:

p = F / A

Áp suất thủy tĩnh:

p = p₀ + ρgh

Lưu lượng thể tích:

Q = ΔV / Δt

Phương trình liên tục cho chất lỏng không nén được trong dòng chảy ổn định:

A₁v₁ = A₂v₂

Cần phân biệt mô hình dòng chảy lý tưởng với dòng chảy thực tế có ma sát, nhiễu động và tổn thất năng lượng.

Không tự tuyên bố một mô hình đơn giản có thể mô tả chính xác thủy động lực học phức tạp.

### 5.4. Nhiệt học và truyền nhiệt

Có thể sử dụng trong bài toán liên quan đến nhiệt độ, làm mát, môi trường hoặc cân bằng nhiệt.

Nhiệt lượng:

Q = mcΔT

Trong đó:

- m là khối lượng.
- c là nhiệt dung riêng.
- ΔT là độ thay đổi nhiệt độ.

Công thức truyền nhiệt có thể lựa chọn theo cơ chế:

- Dẫn nhiệt.
- Đối lưu.
- Bức xạ nhiệt.

Ví dụ định luật Fourier cho dẫn nhiệt:

q = -k∇T

Trong đó q là mật độ dòng nhiệt và k là hệ số dẫn nhiệt trong mô hình vật liệu phù hợp.

Không sử dụng một công thức truyền nhiệt duy nhất để đại diện cho toàn bộ hệ thống nếu có nhiều cơ chế trao đổi nhiệt đáng kể.

### 5.5. Điện học

Phù hợp với các dự án mô phỏng mạch hoặc hệ thống điện.

Định luật Ohm:

V = IR

Công suất điện:

P = VI

Năng lượng điện:

E = Pt

Khi mô hình mạch điện, phải phân biệt:

- Mạch một chiều và xoay chiều.
- Điện áp và dòng điện.
- Điện trở, tụ điện và cuộn cảm.
- Công suất tức thời và công suất trung bình.

Không được sử dụng công thức mạch điện một chiều cho các tình huống xoay chiều phức tạp mà không có giả định thích hợp.

### 5.6. Các lĩnh vực vật lý khác

Tùy theo đề tài, có thể cân nhắc:

- Dao động và sóng.
- Quang học.
- Điện từ học.
- Vật lý môi trường.
- Vật lý thiên văn.
- Cơ học thống kê.
- Nhiệt động lực học.

Chỉ phát triển khi có yêu cầu cụ thể, dữ liệu đầu vào và khả năng kiểm chứng.

## 6. Xây dựng mô hình toán học và vật lý

Mỗi mô hình mới cần có một tài liệu mô tả theo cấu trúc thống nhất.

### 6.1. Mô tả vấn đề

Nêu rõ hiện tượng hoặc vấn đề cần giải quyết.

Không dùng mô tả chung chung như "áp dụng vật lý để mô phỏng thực tế".

### 6.2. Biến và tham số

Lập bảng gồm:

| Tên | Ký hiệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| Ví dụ | x | Vị trí | m | Theo phạm vi mô hình |

Phân biệt biến trạng thái, biến đầu vào, biến quyết định và tham số cố định.

### 6.3. Giả định

Mỗi mô hình phải ghi các giả định quan trọng.

Ví dụ:

- Bỏ qua sức cản không khí.
- Vật thể được xem như chất điểm.
- Nhiệt độ môi trường không thay đổi.
- Chuyển động xảy ra trong mặt phẳng.
- Dữ liệu đầu vào được xem là chính xác trong một khoảng sai số.

Chỉ đưa ra những giả định phù hợp với bài toán thực tế.

### 6.4. Công thức và cơ sở lý thuyết

Mỗi công thức phải có:

1. Công thức.
2. Tên hoặc cơ sở lý thuyết.
3. Giải thích các biến.
4. Điều kiện áp dụng.
5. Cách sử dụng trong dự án.

Nếu công thức được biến đổi từ công thức gốc, phải ghi lại các bước biến đổi quan trọng.

### 6.5. Chuyển thành thuật toán

Mô tả cách triển khai:

- Đầu vào.
- Các bước xử lý.
- Điều kiện dừng.
- Đầu ra.
- Trường hợp ngoại lệ.

Không nhảy trực tiếp từ công thức sang code mà bỏ qua cách tính toán.

### 6.6. Kiểm tra

Cần có ít nhất:

- Một trường hợp thông thường.
- Một trường hợp biên.
- Một trường hợp đầu vào không hợp lệ.
- Một trường hợp so sánh với kết quả tính tay hoặc kết quả tham chiếu.

## 7. Mô phỏng số và tính toán

### 7.1. Bước thời gian

Đối với mô phỏng theo thời gian, cần xác định bước thời gian Δt.

Bước thời gian lớn có thể làm mô phỏng kém chính xác hoặc mất ổn định.

Bước thời gian quá nhỏ có thể làm tăng thời gian tính toán.

Không lựa chọn Δt chỉ theo cảm tính. Cần thử nghiệm và so sánh kết quả ở nhiều giá trị phù hợp.

**Áp dụng với lưới ngập 2-D (§7.5 của DOC-02).** Dùng `η = z + h` để tính gradient mặt nước, không dùng riêng gradient độ sâu khi đáy thay đổi. Thông lượng qua một mặt phải được cộng/trừ với cùng giá trị cho hai ô láng giềng. `local_inertial` và `diffusive_wave` có điều kiện bước thời gian khác nhau; tính lại giới hạn theo trạng thái hiện tại và cả phần nước có thể được nạp bởi mưa trong bước. Nếu mưa là IDF alternating-block, không thay chuỗi mưa theo phút bằng một cường độ trung bình duy nhất; cắt bước tại ranh giới block/phút để áp đúng forcing.

### 7.2. Phương pháp số

Tùy bài toán có thể lựa chọn:

- Euler.
- Euler bán ẩn.
- Runge-Kutta.
- Phương pháp sai phân hữu hạn.
- Phương pháp lặp.
- Phương pháp Monte Carlo.

Không bắt buộc triển khai phương pháp nâng cao nếu phương pháp đơn giản đáp ứng yêu cầu.

### 7.3. Ổn định

Cần chú ý:

- Sai số tích lũy.
- Bước thời gian.
- Giá trị khởi tạo.
- Miền giá trị.
- Điều kiện biên.
- Khả năng phân kỳ.

Nếu thuật toán không hội tụ hoặc kết quả dao động bất thường, phải xem xét lại mô hình và phương pháp tính.

### 7.4. Kiểm tra giới hạn

Thử nghiệm với các tình huống đặc biệt:

- Giá trị đầu vào bằng 0.
- Giá trị cực nhỏ.
- Giá trị lớn.
- Không có lực hoặc tác động.
- Không có vật thể hoặc phần tử.
- Trạng thái ban đầu cân bằng.

Kết quả phải có ý nghĩa theo giả định của mô hình.

## 8. Triển khai công thức trong code

- Tách phần tính toán khỏi giao diện khi cần thiết.
- Mỗi hàm tính toán nên có nhiệm vụ rõ ràng.
- Tránh đưa công thức dài vào một biểu thức khó đọc.
- Kiểm tra kiểu dữ liệu và miền giá trị đầu vào.
- Tránh chia cho 0.
- Tránh tràn số và lỗi độ chính xác số thực.
- Không làm tròn quá sớm trong quá trình tính.
- Chỉ làm tròn khi hiển thị hoặc khi mô hình yêu cầu.
- Không dùng số ngẫu nhiên nếu chưa xác định cách sinh và kiểm soát kết quả.

Nếu sử dụng thư viện toán học, phải ghi rõ thư viện và mục đích sử dụng.

Không tự viết lại những thuật toán số phức tạp khi thư viện tiêu chuẩn đã có giải pháp đáng tin cậy và phù hợp.

## 9. Kiểm chứng mô hình

### 9.1. Kiểm tra bằng tay

Chọn một ví dụ nhỏ có thể tính thủ công.

So sánh kết quả của chương trình với kết quả tính tay.

### 9.2. Kiểm tra tính hợp lý

Xem xét kết quả có phù hợp với ý nghĩa của đại lượng hay không.

Ví dụ:

- Khối lượng không được âm nếu mô hình yêu cầu khối lượng vật lý thông thường.
- Khoảng cách không âm.
- Xác suất nằm trong khoảng [0, 1].
- Nhiệt độ không được vượt khỏi phạm vi hợp lệ mà mô hình cho phép.
- Tổng xác suất của một phân phối rời rạc đầy đủ phải bằng 1 trong giới hạn sai số số học.

### 9.3. Kiểm tra bảo toàn

Khi mô hình có đại lượng bảo toàn, hãy kiểm tra:

- Bảo toàn khối lượng.
- Bảo toàn năng lượng.
- Bảo toàn động lượng.
- Bảo toàn dòng điện tại nút.

Chỉ kiểm tra định luật bảo toàn phù hợp với hệ thống và giả định của mô hình.

Với solver ngập 2-D có biên kín và sink nội miền, kiểm tra ngân sách thể tích:

`V_final = V_initial + V_runoff - V_infiltration - V_drainage - V_pumped`.

Runoff từ SCS-CN là lượng mưa dư; không trừ thêm infiltration tương ứng CN lần thứ hai. Nếu có thấm hậu mưa thì khai báo nó là sink riêng. Không tự `max(0, h)` để che trạng thái âm sau một bước mất ổn định; phải giới hạn thông lượng bảo toàn trước cập nhật hoặc báo lỗi. Với mọi mảng lưới, ghi rõ `nx`, `ny`, `dx_m`, `dy_m` và thứ tự flatten; test ít nhất một lưới không vuông để bắt lỗi đảo trục.

### 9.4. Kiểm tra độ nhạy

Thay đổi từng tham số trong một phạm vi hợp lý.

Quan sát mức thay đổi của kết quả để hiểu tham số nào tác động mạnh.

Không kết luận mối quan hệ nhân quả từ một thử nghiệm độ nhạy đơn lẻ nếu mô hình chưa được phân tích đầy đủ.

### 9.5. Phân biệt các loại kiểm tra

- Unit test: kiểm tra từng hàm tính toán.
- Integration test: kiểm tra nhiều thành phần phối hợp.
- Validation: kiểm tra mô hình có phù hợp với mục tiêu thực tế hay không.
- Verification: kiểm tra chương trình có triển khai đúng mô hình đã định nghĩa hay không.

## 10. Dữ liệu và tham số

Mọi tham số được sử dụng cần được phân loại:

- Giá trị lấy từ đề bài.
- Giá trị lấy từ tài liệu tham khảo.
- Giá trị đo được.
- Giá trị giả định.
- Giá trị được lựa chọn để thử nghiệm.

Không được biến một tham số giả định thành thông số thực tế trong báo cáo.

Khi sử dụng dữ liệu ngoài:

- Ghi rõ nguồn.
- Ghi đơn vị.
- Ghi thời điểm hoặc phạm vi dữ liệu nếu có.
- Kiểm tra dữ liệu thiếu và dữ liệu bất thường.
- Không tự tạo dữ liệu rồi trình bày như dữ liệu đo thực nghiệm.

## 11. Tài liệu hóa

Mỗi mô hình quan trọng nên được mô tả trong một tài liệu riêng hoặc một phần rõ ràng của tài liệu dự án.

Cấu trúc đề xuất:

1. Tên mô hình.
2. Mục tiêu sử dụng.
3. Cơ sở lý thuyết.
4. Giả định.
5. Các biến và tham số.
6. Công thức.
7. Phương pháp giải.
8. Cách triển khai trong code.
9. Kết quả thử nghiệm.
10. Sai số và giới hạn.
11. Tài liệu tham khảo.

Các công thức phải được trình bày nhất quán và có giải thích bằng lời.

## 12. Quy tắc phản biện giữa các AI

Khi một AI đề xuất công thức hoặc mô hình:

**AI đề xuất** phải cung cấp:

- Bài toán cần giải.
- Cơ sở công thức.
- Giả định.
- Cách triển khai.
- Ví dụ tính toán.

**AI phản biện** phải kiểm tra:

- Công thức có phù hợp không?
- Biến có đúng ý nghĩa không?
- Đơn vị có tương thích không?
- Có điều kiện áp dụng nào bị bỏ qua không?
- Thuật toán có tính được kết quả không?
- Kết quả có hợp lý không?
- Có cách đơn giản hơn không?

AI triển khai chỉ bắt đầu sau khi những vấn đề quan trọng đã được làm rõ.

Không được xem việc nhiều AI đồng ý với nhau là bằng chứng toán học đúng. Công thức phải được kiểm tra dựa trên cơ sở lý thuyết và tính toán độc lập.

## 13. Quy tắc giới hạn phạm vi

- Không sử dụng phương trình vi phân chỉ để làm báo cáo trông chuyên sâu.
- Không sử dụng mô hình vật lý phức tạp nếu chưa có dữ liệu và điều kiện đầu vào.
- Không tuyên bố mô phỏng chính xác thế giới thực khi chỉ sử dụng mô hình gần đúng.
- Không đưa công thức không liên quan đến chức năng.
- Không thêm thuật toán tối ưu nếu chưa xác định hàm mục tiêu và ràng buộc.
- Không dùng kết quả ngẫu nhiên làm bằng chứng chắc chắn.
- Không trình bày giả định như định luật vật lý.
- Không nhầm lẫn giữa mô hình lý thuyết và kết quả thực nghiệm.

## 14. Tiêu chí hoàn thành một mô hình

Một mô hình toán học hoặc vật lý chỉ được coi là hoàn thành khi:

- Bài toán được mô tả rõ ràng.
- Công thức có cơ sở.
- Các biến và đơn vị được giải thích.
- Giả định đã được ghi lại.
- Thuật toán có thể triển khai.
- Có ít nhất một ví dụ kiểm tra.
- Có kiểm tra trường hợp biên phù hợp.
- Kết quả không mâu thuẫn với các giả định.
- Giới hạn của mô hình được công bố.

## 15. Nguyên tắc cuối cùng

Toán học là công cụ mô tả và giải quyết bài toán.

Vật lý là cơ sở để mô hình hóa các hiện tượng tự nhiên khi dự án có liên quan.

Lập trình là cách triển khai mô hình thành một hệ thống có thể chạy và kiểm tra.

Ba phần này phải liên kết với nhau, nhưng không được đánh đồng.

**Một mô hình đơn giản, đúng giả định và kiểm chứng được tốt hơn một mô hình phức tạp nhưng không giải thích hoặc kiểm tra được.**

## 16. Đưa trạng thái mô phỏng lên không gian 3-D

Viewer là lớp trình bày, không phải solver thứ hai. Nó phải dùng trực tiếp kết quả API; không tự tạo dữ liệu để làm cảnh 3-D trông sinh động.

### 16.1 Luồng dữ liệu bắt buộc

`Python solver → JSON snapshot → Express validation → MongoDB run result → React state → Three.js mesh`.

Mỗi ranh giới phải giữ nguyên ID và đơn vị. Đặc biệt, CTM phải truyền từng cell tại mỗi snapshot, gồm `count_pcu`, mật độ PCU/km/làn, tốc độ km/h, sức chứa PCU, hệ số năng lực/tốc độ và `occupancy_ratio`. Tổng `count_pcu` phải bằng `vehicles_in_network` trong sai số cho phép; hàng đợi gốc phải được báo riêng. Không được đưa object lồng nhau vào bộ kiểm tra vốn chỉ chấp nhận number phẳng.

Flood-lite truyền `depths_m` theo đúng thứ tự mảng cell lưu vực. Trước khi vẽ, phải xác nhận số độ sâu khớp số cell và mỗi giá trị là số hữu hạn, không âm. Khi thiếu một ô, hiển thị trạng thái không đầy đủ hoặc từ chối payload; không tự lấy `max_depth_m` thay cho độ sâu từng ô.

### 16.2 Nguyên tắc hình học và thứ nguyên

- Phân biệt tọa độ vật lý (m, CRS) với tọa độ đồ họa (world units). Tỷ lệ đồ họa chỉ dùng để bố cục camera và mesh, không được dùng lại trong phương trình hoặc KPI.
- Gắn từng mesh đường với `link_id` + `cell_index`; màu mesh lấy từ tốc độ/mật độ cell thực ở snapshot đang chọn.
- Ô nước có mesh riêng, nhận `depths_m[i]` tương ứng. Không dùng mặt nước toàn vùng để thay đổi đồng loạt theo `max_depth_m`.
- Nếu phóng đại chiều cao nước, phải khai báo rõ hệ số hiển thị. Không được thay đổi độ sâu hoặc thể tích trong dữ liệu solver.
- Marker phương tiện chỉ là biểu tượng occupancy khi mô hình không có trajectory/vehicle ID. Không gọi đó là quỹ đạo thật hoặc dùng nó để đo tốc độ.
- Nếu dataset thiếu CRS/DEM/tọa độ tuyến, phải ghi "synthetic / chưa georeference" trong giao diện và báo cáo.

**Hợp đồng depth-grid cho mô hình 2-D.** Với mô hình lưới `nx × ny`, dữ liệu độ sâu phải mang `nx`, `ny`, `dx_m`, `dy_m` và quy ước flatten rõ ràng (`row-major-yx`). Renderer khôi phục chỉ số `k = j·nx + i`; không tự suy đoán thứ tự hoặc nội suy sang ô địa lý khi chưa có transform/CRS. Mỗi snapshot phải giữ `t_s` là thời gian solver thực tích lũy, không tính lại bằng `step × dt` khi `dt` thích nghi. `shallowwater2d.py` là benchmark dam-break đáy phẳng; `urban_flood2d.py` là lớp ngập tổng hợp có bed elevation, local-inertial/diffusive-wave, nguồn SCS-CN/IDF và sink Manning/bơm. Hai đầu ra phải gắn đúng nhãn và không thay thế độ sâu Flood-lite trong run mặc định. Khi áp lên 3D, `dx_m:dy_m` quyết định tỷ lệ ô; hệ số phóng đại đứng chỉ là hình ảnh, không đổi depth hoặc volume.

### 16.3 Tính tất định và kiểm thử

Renderer không dùng `Math.random()` để tạo xe giả cho kết quả. Cùng một run và cùng chỉ số phút phải cho cùng màu cell, vị trí tile và số marker. Bố trí tổng hợp phải ổn định theo ID, không thay đổi khi render lại.

Một tích hợp mô phỏng–3D được chấp nhận khi đồng thời đạt:

1. Test số: tổng PCU các cell khớp tổng PCU trong mạng; mật độ và tốc độ hữu hạn, không âm; occupancy thuộc [0, 1].
2. Test thứ tự: cell `i` lấy `depths_m[i]` và metadata cell `i`, không đảo index.
3. Test API: payload nested được kiểm tra kiểu và miền thay vì bị ép thành số phẳng hoặc bỏ qua.
4. Test timeline: đổi phút làm đổi mesh theo đúng snapshot; pause giữ nguyên trạng thái solver.
5. Test thiếu dữ liệu: run cũ không có per-cell snapshot phải báo thiếu; không tạo dữ liệu giả để lấp chỗ trống.
6. Test tái lập: cùng input và phiên bản code cho cùng snapshot và digest.
7. Test grid physics: lake-at-rest trên đáy dốc, cân bằng thể tích có nguồn/sink, forcing IDF qua ranh giới phút, Froude `Fr < 1` đối với miền hợp lệ và lưới không vuông để xác nhận thứ tự chỉ số.

### 16.4 Trình tự thực hiện khi mở rộng mô hình

Trước hết hoàn thiện mô hình và invariants; tiếp theo thêm trường state có đơn vị vào API contract; sau đó mới thêm hình học; cuối cùng mới thêm animation. Không thêm hiệu ứng chuyển động trước khi đã có trường dữ liệu vật lý điều khiển nó. Phần hình ảnh phải ghi rõ nguồn, tỷ lệ hiển thị, giả định và giới hạn, để không gây hiểu nhầm rằng một cảnh procedural đã được hiệu chuẩn thực địa.
