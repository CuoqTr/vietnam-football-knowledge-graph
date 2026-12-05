# Tiến độ đồ án cuối kỳ

Cập nhật: **05/12/2026**

Đối chiếu theo [`Finals-Rubric.md`](Finals-Rubric.md). Tệp rubric chỉ được đọc, không chỉnh sửa. Các trạng thái dưới đây ghi nhận bằng chứng đang có trong repository, không phải dự đoán điểm.

## Tóm tắt

- **Đã có:** bộ dữ liệu bóng đá được làm sạch và nạp vào Neo4j; pipeline thu thập/trích xuất; phân tích PageRank, cộng đồng, k-core và chỉ số thế giới nhỏ; chatbot web dùng Qwen 2.5 7B để phân loại câu hỏi và truy vấn đồ thị.
- **Còn thiếu quan trọng:** đánh giá độc lập chất lượng đồ thị trên đúng bộ dữ liệu chính; đánh giá mô hình SLM; GraphRAG đầy đủ; giao diện trực quan hóa đồ thị con và chỉ số phân tích; bộ câu hỏi đánh giá chatbot; slide và bản báo cáo cuối đã biên dịch, đồng bộ.
- **Bộ dữ liệu cần dùng thống nhất:** `football_graph/cleaned_2026_11_09/` — **1.130 nút, 13.380 quan hệ, 15 loại quan hệ**. Không trộn số liệu của các phiên bản khác.

## 1. Làm giàu và phân tích dữ liệu — 2 điểm

| Tiêu chí rubric | Trạng thái | Hiện có và việc còn thiếu |
|---|---|---|
| Thu thập, lựa chọn dữ liệu văn bản để làm giàu (0,5) | **Đã làm, cần chốt phiên bản trong báo cáo** | Pipeline thu thập Wikipedia tiếng Việt/Anh, có metadata và revision; bộ chính đã làm sạch, giữ URL bằng chứng. Chốt phạm vi và dùng thống nhất hai CSV của bộ chính. Xem [`football_graph/PIPELINE.md`](football_graph/PIPELINE.md), [`docs/DATASETS.md`](docs/DATASETS.md). |
| Mô hình nhận dạng thực thể/nút (0,5) | **Một phần** | Có dùng liên kết Wikipedia/Infobox và luật để nhận diện, phân giải, chuẩn hóa thực thể. Chưa có NER học máy hoặc SLM trích xuất thực thể được đánh giá; còn nguy cơ bỏ sót tên không có wikilink và nhầm thực thể. |
| Mô hình nhận dạng quan hệ/cạnh (0,5) | **Đã có baseline; cần đánh giá chất lượng** | Có trích xuất Infobox và luật NLP; đầu ra NLP chưa duyệt được giữ ở hàng chờ, không tự động nhập vào graph chính. Tập chính có 15 loại quan hệ. Cần xác nhận chiều, loại quan hệ, thực thể và thời gian bằng nhãn độc lập. |
| Phương án đánh giá chất lượng đồ thị (0,5) | **Có công cụ/thiết kế, chưa hoàn tất đánh giá chính thức** | Có mẫu kiểm tra và script chấm ở các lượt dựng khác; kiểm tra CSV/Neo4j xác nhận tính toàn vẹn kỹ thuật. Chưa có kết quả precision/recall/F1 độc lập áp dụng cho đúng bộ `cleaned_2026_11_09`. Không dùng mẫu của snapshot khác để kết luận chất lượng bộ chính. |

## 2. Thuật toán phân tích mạng xã hội — 1,5 điểm

| Tiêu chí rubric | Trạng thái | Hiện có và việc còn thiếu |
|---|---|---|
| Thế giới nhỏ, khoảng cách ngắn nhất trung bình (0,5) | **Đã phân tích; cần đồng bộ bản báo cáo cuối** | Báo cáo bộ chính ghi thành phần lớn nhất có 1.109 nút, khoảng cách ngắn nhất trung bình 2,71 cạnh; có đối chứng với đồ thị ngẫu nhiên cùng quy mô, số cạnh. Cần giữ cách tính, số liệu và giải thích nhất quán trong bản báo cáo hoàn chỉnh. |
| Xếp hạng nút, ví dụ PageRank (0,5) | **Đã làm** | PageRank đã tính, ghi vào thuộc tính nút Neo4j và xuất trong `football_graph/clean_neo4j/node_metrics.csv`; có bảng xếp hạng trong báo cáo. |
| Phát hiện cộng đồng và tìm hạt nhân (0,5) | **Đã làm** | Có Louvain: 28 cộng đồng, modularity 0,335; k-core lớn nhất bằng 19. Kết quả được nêu trong [`football_graph/clean_neo4j/BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md) và các chương Typst. Cần thống nhất phần diễn giải với bản báo cáo cuối. |

## 3. Ứng dụng đồ thị tri thức — chọn chatbot hỏi đáp (4,5 điểm)

| Tiêu chí rubric | Trạng thái | Hiện có và việc còn thiếu |
|---|---|---|
| Chọn SLM có không quá 9 tỷ tham số (1) | **Đã tích hợp bước đầu; chưa có báo cáo đánh giá** | Ollama dùng model `qwen2.5:7b` (7 tỷ tham số theo tên model). Chatbot dùng model để phân loại intent và lấy tên thực thể trước khi truy vấn. Cần ghi model card/phiên bản/lượng tử hóa và cấu hình chạy; đánh giá khả năng hiểu tiếng Việt, JSON, độ trễ và tài nguyên trên bộ câu hỏi hoặc dữ liệu cố định. |
| Biểu diễn đồ thị tri thức và áp dụng RAG, ưu tiên GraphRAG (0,5) | **Một phần** | Bộ dữ liệu đã biểu diễn trong Neo4j; chatbot lấy quan hệ, đường đi và nguồn làm dữ kiện trả lời. Tuy nhiên chưa có vector index, truy xuất ngữ nghĩa trên tài liệu hay GraphRAG đầy đủ; câu trả lời hiện được dựng từ mẫu dựa trên kết quả Cypher thay vì mô hình sinh câu trả lời. |
| Chatbot Multi-hop, biểu diễn đồ thị, thể hiện phân tích mạng và giao diện/số liệu (3) | **Một phần** | Có giao diện web, phân giải tên trùng, trạng thái nguồn, quan hệ một bước, CLB chung và đường đi ngắn nhất tối đa 4 cạnh. Trang có vùng hội thoại cuộn độc lập. Chưa có sơ đồ trực quan cho đồ thị con/đường đi, chưa đưa các chỉ số mạng như PageRank, cộng đồng và k-core thành phần rõ ràng trong giao diện; chưa có bộ câu hỏi chuẩn để đo độ đúng, độ đúng đường đi, nguồn và độ trễ. |

Hướng dẫn và mô tả chatbot: [`docs/CHATBOT.md`](docs/CHATBOT.md), [`football_graph/chatbot/README.md`](football_graph/chatbot/README.md). Có kiểm thử chức năng cho bộ phân tích intent, chuẩn hóa tên, nguồn và định dạng câu trả lời; các kiểm thử này **không** thay thế đánh giá chất lượng chatbot trên tập câu hỏi độc lập.

## 4. Slide, trình bày và báo cáo — 2 điểm

| Tiêu chí rubric | Trạng thái | Hiện có và việc còn thiếu |
|---|---|---|
| Slide đẹp, phân tích rõ (0,5) | **Chưa thấy trong repository** | Không tìm thấy tệp `.ppt`, `.pptx` hoặc `.odp`. Cần tạo slide với phiên bản dữ liệu, phương pháp, kết quả, ví dụ multi-hop và giới hạn. |
| Trình bày tốt (0,5) | **Chưa thể xác nhận từ mã nguồn** | Đây là phần thực hiện khi bảo vệ; cần phân công, tập dượt và demo ứng dụng trên Neo4j. |
| Báo cáo đầy đủ, rõ và đẹp (0,5) | **Có nội dung, chưa hoàn tất bản cuối đồng bộ** | Có chương Typst và báo cáo phân tích. Tuy nhiên `bao_cao_typst/ban-xem.typ` vẫn ghép chương cũ; PDF `chuong-5-7.pdf` cũng thuộc phiên bản cũ. Cần rà soát các chương theo đúng bộ chính, biên dịch một PDF hoàn chỉnh và kiểm tra số liệu/hình/nguồn. Xem cảnh báo tại [`docs/DATASETS.md`](docs/DATASETS.md). |
| Trả lời câu hỏi của giảng viên (0,5) | **Chưa thể xác nhận từ mã nguồn** | Chuẩn bị trả lời về chất lượng dữ liệu, nguồn, truy vấn Multi-hop, giới hạn và cách đánh giá; không thể kết luận tiêu chí trình bày miệng chỉ từ repository. |

## Việc cần làm tiếp theo

### Ưu tiên 1 — Chốt số liệu và đánh giá

- Đóng băng bộ `cleaned_2026_11_09` cùng checksum/phiên bản để báo cáo và chatbot cùng dùng một nguồn.
- Lấy mẫu phân tầng theo loại quan hệ từ bộ chính; ít nhất hai người đối chiếu thực thể, chiều, loại quan hệ, thời gian và nguồn.
- Tính và báo cáo precision kèm cỡ mẫu; chỉ tính recall/F1 nếu có corpus gán nhãn đầy đủ phù hợp. Lưu lỗi và giới hạn, không lấy kiểm thử cấu trúc làm bằng chứng độ chính xác.

### Ưu tiên 2 — Đánh giá SLM và chatbot

- Ghi chính xác model ID, phiên bản/model card, số tham số, lượng tử hóa, cấu hình máy và prompt.
- Tạo bộ câu hỏi cố định gồm câu hỏi một bước, hai bước, nhiều bước và câu không có đáp án; lưu đường đi và nguồn kỳ vọng.
- Đo độ đúng thực thể/intent, câu trả lời, đường đi, dẫn nguồn và độ trễ; đánh dấu rõ câu không đủ bằng chứng.
- Hoàn thiện biểu diễn đồ thị con và các chỉ số PageRank/cộng đồng/k-core trong giao diện; nếu triển khai GraphRAG, mô tả và đánh giá riêng cách truy xuất đó.

### Ưu tiên 3 — Hoàn thiện sản phẩm nộp

- Tạo slide và chuẩn bị kịch bản demo chatbot trên dữ liệu Neo4j.
- Đồng bộ mọi chương Typst với đúng bộ dữ liệu chính, sửa tài liệu tổng hợp còn dùng chương cũ, biên dịch và kiểm tra PDF cuối.
- Chuẩn bị phần trình bày và câu trả lời cho các giới hạn dữ liệu, nguồn Wikipedia, chất lượng trích xuất, thiết kế truy vấn và kết quả đánh giá.

## Kiểm chứng đã có trong repository

- Bộ chính có 1.130 nút và 13.380 quan hệ; script phân tích đã đối chiếu bản ghi nhập Neo4j với CSV.
- Báo cáo bộ chính ghi PageRank, Louvain, k-core, thành phần liên thông, khoảng cách trung bình và đối chứng ngẫu nhiên cho phân tích thế giới nhỏ.
- Chatbot có truy vấn Neo4j cố định, nguồn/evidence status và truy vấn đường đi tối đa 4 cạnh.
- Có kiểm thử chatbot tại `football_graph/test_chatbot.py`; cần tiếp tục bổ sung bộ đánh giá theo yêu cầu ở trên.
