# Quy trình chấm Giai đoạn 6

## Dữ liệu và ngưỡng kiểm tra

- Trích xuất dùng tập phát triển Giai đoạn 3 và 18 đoạn kiểm thử thuộc các bài Wikipedia khác. Nhãn ghi kiểu thực thể, ID trong snapshot, vai trò và hai đầu khoảng năm. Với Infobox, chủ thể là người trong tiêu đề bài. Với đoạn văn, chỉ gán thực thể xuất hiện trong đoạn. Nhãn rỗng ở các ca thử việc, nhắc tên và giữ chức chủ tịch theo phạm vi quan hệ của pipeline.
- Hỏi đáp dùng 4 câu phát triển đã có và 24 câu kiểm thử. Hai cách hỏi đảo CLB ở Q08/Q09 thuộc cùng tập. Nguồn Wikipedia dùng chung giữa các tập vì là cơ sở tri thức. Ca 3-hop dương tính nằm trong tập phát triển. Hai ca 3-hop kiểm tra giới hạn năm và số hop tái sử dụng thực thể của demo.
- `paths` chứa các dãy cạnh chuẩn theo thứ tự duyệt, có thể liệt kê nhiều phương án hợp lệ. `coverage_gap` chỉ ra ít nhất một đường có căn cứ trong corpus lớn nhưng thiếu một hoặc nhiều nguồn đã duyệt trong corpus chạy thử. `needs_clarification` áp dụng cho tên thiếu hoặc mơ hồ.
- Điều kiện nghiệm thu kỹ thuật là API đúng hợp đồng trên toàn bộ câu hỏi, mỗi đường trả về nối đúng đầu cạnh và có nguồn cho từng cạnh, các câu hồi quy 1–3 hop vượt qua, và tên mơ hồ hoặc mốc năm thiếu được xử lý theo phạm vi. Báo cáo số đo thực nghiệm theo từng nhóm. Tập nhỏ chưa đủ để đặt ngưỡng chất lượng tổng quát.

## So sánh

- Ba cấu hình dùng cùng Qwen2.5-7B-Instruct Q2_K, cùng câu hỏi, seed, giới hạn sinh và prompt JSON. SLM thuần nhận câu hỏi, RAG văn bản nhận tối đa sáu đoạn gần nhất theo vector E5, GraphRAG nhận đường đi và các đoạn hỗ trợ tương ứng. Hai cấu hình có truy xuất dùng cùng corpus Giai đoạn 5. Chạy thêm API triển khai để đo riêng hiệu năng và tính đúng của hệ thống thật.
- Chấm độ đúng theo trạng thái và tập dữ kiện chuẩn hóa. Dữ kiện phải khớp người, loại quan hệ, đối tượng và các mốc năm. API triển khai được kiểm tra cả thứ tự và hướng các cạnh. Phép so sánh chung chấm tập dữ kiện vì mô hình SLM thuần không có ID đồ thị.
- Với mỗi câu trả lời được trong corpus, đo Recall@6 theo một đường chuẩn hợp lệ và ghi nguồn đã lấy. Chấm tham chiếu nguồn đầu ra theo đúng ID đoạn và quan hệ đã kiểm tra. Số đo nguồn kiểm tra ánh xạ tới trích đoạn đã đối chiếu trong corpus. Các câu trả lời của mô hình có dữ kiện dư, lệch năm hoặc thiếu cạnh được chấm sai.
- Ghi từng câu, trạng thái, độ trễ trung vị và P95, độ dài context, token prompt từ server và sự cố vận hành. Lỗi vận hành được đếm riêng. Tỷ lệ trên các ca có thể trả lời ghi riêng với tỷ lệ trên toàn tập để thấy ảnh hưởng của câu thiếu bằng chứng.
