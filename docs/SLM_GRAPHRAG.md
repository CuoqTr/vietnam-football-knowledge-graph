# Chạy và duyệt toàn bộ SLM–GraphRAG

Bản tích hợp sử dụng dữ liệu bóng đá đã làm sạch, Qwen2.5-7B, embedding E5 và Neo4j. Sáu giai đoạn dùng chung thư mục dự án `C:\Mạng XH`. Điểm vào để duyệt chatbot là [cổng 8000](http://127.0.0.1:8000/).

## Chạy trên máy hiện tại

Mở PowerShell và giữ cửa sổ này mở trong lúc dùng chatbot.

```powershell
Set-Location -LiteralPath 'C:\Mạng XH'
.\scripts\start_graphrag.ps1
```

Script kết nối Neo4j hoặc khởi động bản cục bộ ở Bolt **7688**, kiểm tra và nạp corpus nếu cần, khởi động Qwen ở **11434** khi chưa có dịch vụ, rồi chạy chatbot ở **8000**. Mở [trạng thái API](http://127.0.0.1:8000/api/health) và kiểm tra `status: ok`, `nodes: 1130` và `relationships: 13380`.

Chạy lại lệnh sẽ dùng tiếp chatbot cùng corpus nếu cổng 8000 đã phục vụ bản tích hợp. Với một Uvicorn cũ chiếm cổng 8000, dừng tiến trình trong cửa sổ PowerShell đã mở nó rồi chạy script. Có thể dùng `-Background` để giữ chatbot chạy nền hoặc `-Port 8001` nếu cần một cổng khác.

## Duyệt từ dữ liệu đến câu trả lời

Khi chatbot đã chạy, mở PowerShell thứ hai và chạy bộ duyệt tổng hợp. Nếu dùng cổng khác, truyền cùng giá trị `-Port` vào hai script.

```powershell
Set-Location -LiteralPath 'C:\Mạng XH'
.\scripts\check_graphrag.ps1
```

| Giai đoạn | Đầu ra trong bản tích hợp | Điểm kiểm tra |
|---|---|---|
| [1. Nền dữ liệu và mô hình](SLM_GRAPHRAG_PHASE1.md) | Snapshot 1.130 nút, 13.380 cạnh, Qwen 7B, E5 và hợp đồng API. | So SHA-256 hai CSV, weights Qwen, ONNX E5 và tokenizer. |
| [2. Corpus có phiên bản](SLM_GRAPHRAG_PHASE2.md) | 555 tài liệu Wikipedia, 5.698 đoạn, gắn revision và vị trí trích đoạn. | Kiểm tra checksum, offset, revision và token trên toàn corpus. |
| [3. Trích xuất và liên kết](SLM_GRAPHRAG_PHASE3.md) | 20 ứng viên ở lượt phát triển, có hàng chờ để người duyệt đối chiếu. | So checksum prompt, tập phát triển và manifest nguồn. Đọc số ứng viên đã duyệt trong báo cáo. |
| [4. Truy xuất 2-hop](SLM_GRAPHRAG_PHASE4.md) | Đường đi CLB ← cầu thủ → CLB, có trích đoạn cho mỗi cạnh. | Hai index Neo4j báo `ONLINE`. Các ca HTTP kiểm tra thứ tự cạnh, năm, giới hạn hop và nguồn. |
| [5. Thời gian, 3-hop và tích hợp](SLM_GRAPHRAG_PHASE5.md) | Hỏi thời gian thi đấu, nhiệm kỳ HLV và cùng cấp đội tuyển. Corpus phục vụ gồm 5 tài liệu, 47 đoạn, 9 quan hệ đã đối chiếu. | Thử các câu bên dưới ở cả hai chế độ. Kiểm tra mốc bỏ ngỏ và thứ tự đường đi. |
| [6. Đánh giá và bàn giao](SLM_GRAPHRAG_PHASE6.md) | Kết quả trên 18 đoạn trích xuất và 24 câu test. API đúng 22/24, gồm 6/6 câu đủ bằng chứng. | Xác minh checksum kết quả đã lưu, chạy lại 38 bài kiểm thử Python và đối chiếu 19 ca hồi quy HTTP ở hai giai đoạn trên. |

Bộ duyệt dùng báo cáo đã lưu cho Giai đoạn 3 và 6. Phần **Chạy lại mô hình và benchmark** bên dưới thực hiện lại các lượt suy luận.

## So sánh chế độ trên chatbot

**Tự động** hỗ trợ hỏi chung về cầu thủ, HLV và CLB. Với các mẫu thời gian và hai CLB được hỗ trợ, chatbot ưu tiên bằng chứng đã đối chiếu rồi có thể dùng hồ sơ Neo4j nếu corpus chưa đủ nguồn. **Chỉ dẫn chứng (1–3 hop)** trả kết quả trong phạm vi corpus đã đối chiếu.

| Câu hỏi thử | Kết quả mong đợi |
|---|---|
| Nguyễn Văn Quyết thi đấu cho Viettel từ năm nào đến năm nào? | **2008–2010**, kèm trường Infobox. |
| Năm 2018, ai từng làm HLV trưởng cho CLB Hà Nội? | **Chu Đình Nghiêm**, nhiệm kỳ **2016–2021** trong tập nguồn đã đối chiếu. |
| Cầu thủ nào từng thi đấu cho cả CLB Huế và Thể Công – Viettel? | **Vũ Văn Quyết** và hai trích đoạn. |
| Những cầu thủ nào từng thuộc cùng một cấp đội tuyển với một cầu thủ từng thi đấu cho Hải Phòng? | **Hải Phòng ← Trịnh Hoa Hùng → U-19 Việt Nam ← Nguyễn Trọng Huy**, đủ ba nguồn. Mỗi cạnh hiển thị khoảng năm riêng. |
| Nguyễn Tiến Linh từng thi đấu cho các CLB nào, từ năm nào đến năm nào? | **Tự động** hiển thị hồ sơ với các năm chưa xác định. **Chỉ dẫn chứng** báo thiếu bằng chứng. |

Mở thẻ dẫn chứng trong một câu có nguồn và kiểm tra trích đoạn cùng liên kết Wikipedia có mã revision. Giai đoạn 6 ghi nhận hai ca còn lệch nhãn với cách gọi **Vissai Ninh Bình**. Chính sách lọc năm yêu cầu đủ hai đầu khoảng thời gian. [Kết quả từng ca và giới hạn đánh giá](SLM_GRAPHRAG_PHASE6.md#kết-quả-hỏi-đáp)

## Chạy lại mô hình và benchmark

Chạy theo thứ tự để hai lượt đo dùng Qwen lần lượt. Đổi tên thư mục `review-extraction` và `review-qa` ở những lần chạy sau. Hai lệnh ghi kết quả riêng vào `runtime/overview`.

```powershell
$python = '.\.venv\Scripts\python.exe'
$weights = 'runtime/phase1/models/qwen2.5-7b-instruct-q2_k.gguf'
& $python -X utf8 -m slm_graphrag.extraction --cases evaluation/phase6/extraction_test.json --weights $weights --output runtime/overview/review-extraction
& $python -X utf8 -m slm_graphrag.evaluate --api-url http://127.0.0.1:8000 --weights $weights --output runtime/overview/review-qa
```

Nếu cần dựng trên máy khác, dùng [hướng dẫn cài môi trường và nhập dữ liệu](SLM_GRAPHRAG_PHASE6.md#chạy-lại-trên-máy-nhóm) và [đường dẫn các tệp mô hình](SLM_GRAPHRAG_PHASE1.md). Các tệp Qwen, llama.cpp và E5 chạy cục bộ được đặt dưới `runtime/phase1`. Nếu máy có thiết bị Vulkan khác, xem tên thiết bị bằng `runtime\phase1\llama-b13004\llama-server.exe --list-devices` và truyền `-Device` khi khởi động.
