# Tiến độ đồ án cuối kỳ

Cập nhật: **05/12/2026**

Đối chiếu theo [`Finals-Rubric.md`](Finals-Rubric.md). Tệp rubric chỉ được đọc, không chỉnh sửa. Các trạng thái dưới đây ghi nhận bằng chứng đang có trong repository, không phải dự đoán điểm.

## Tóm tắt

- **Đã có:** bộ dữ liệu bóng đá được làm sạch và nạp vào Neo4j; pipeline thu thập/trích xuất; phân tích PageRank, cộng đồng, k-core và chỉ số thế giới nhỏ; chatbot web dùng Qwen 2.5 7B để phân loại câu hỏi và truy vấn đồ thị.
- **Còn thiếu quan trọng:** đánh giá độc lập chất lượng đồ thị trên đúng bộ dữ liệu chính; đánh giá mô hình SLM; GraphRAG đầy đủ; giao diện trực quan hóa đồ thị con và chỉ số phân tích; bộ câu hỏi đánh giá chatbot; slide và bản báo cáo cuối đã biên dịch, đồng bộ.
- **Bộ dữ liệu cần dùng thống nhất:** `football_graph/cleaned_2026_11_09/` — **1.130 nút, 13.380 quan hệ, 15 loại quan hệ**. Không trộn số liệu của các phiên bản khác.

## 1. Làm giàu và phân tích dữ liệu — 2 điểm

| Tiêu chí rubric | Trạng thái | Hiện có | Còn thiếu |
|---|---|---|---|
| Thu thập, lựa chọn dữ liệu văn bản để làm giàu (0,5) | **Đã làm, cần chốt phiên bản trong báo cáo** | Pipeline chọn seed và thu thập Wikipedia tiếng Việt/Anh, lưu revision/metadata; pipeline điều phối các bước xử lý. Xem [`collect_wikipedia.py`](football_graph/collect_wikipedia.py), [`pipeline.py`](football_graph/pipeline.py), [`wiki_client.py`](football_graph/wiki_client.py), [`PIPELINE.md`](football_graph/PIPELINE.md). | Chốt phạm vi dữ liệu và dùng nhất quán hai CSV của bộ `cleaned_2026_11_09` trong toàn bộ báo cáo cuối. |
| Mô hình nhận dạng thực thể/nút (0,5) | **Một phần** | Phân loại nút từ Infobox và trang Wikipedia; phân giải endpoint theo redirect/langlinks, không gộp tên bằng fuzzy matching. Xem [`build_dataset.py`](football_graph/build_dataset.py), [`resolve_entities.py`](football_graph/resolve_entities.py). | Chưa có NER học máy hoặc SLM nhận dạng thực thể được đánh giá. Cách hiện tại có thể bỏ sót tên không có wikilink và nhầm hoặc chưa phân loại được thực thể. |
| Mô hình nhận dạng quan hệ/cạnh (0,5) | **Đã có baseline; cần đánh giá chất lượng** | Có trích xuất quan hệ từ Infobox và NLP theo luật; kết quả NLP chưa duyệt được đưa vào hàng chờ thay vì tự nhập graph chính. Xem [`extract_relations.py`](football_graph/extract_relations.py), [`build_dataset.py`](football_graph/build_dataset.py). | Chưa xác nhận bằng nhãn độc lập tính đúng của thực thể, chiều/loại quan hệ, thời gian và nguồn. Bộ dữ liệu chính có 15 loại quan hệ nhưng số lượng loại không chứng minh độ chính xác. |
| Phương án đánh giá chất lượng đồ thị (0,5) | **Có công cụ/thiết kế, chưa hoàn tất đánh giá chính thức** | Có script chuẩn bị mẫu audit, chấm precision và tính khoảng tin cậy; script phân tích cũng đối chiếu dữ liệu Neo4j với CSV để kiểm tra tính toàn vẹn kỹ thuật. Xem [`evaluate_extraction.py`](football_graph/evaluate_extraction.py), [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py). | Chưa có kết quả precision/recall/F1 độc lập áp dụng cho đúng bộ `cleaned_2026_11_09`. Kiểm tra cấu trúc CSV/Neo4j không thay thế đánh giá tính đúng; không dùng mẫu của snapshot khác để kết luận chất lượng bộ chính. |

## 2. Thuật toán phân tích mạng xã hội — 1,5 điểm

| Tiêu chí rubric | Trạng thái | Hiện có | Còn thiếu |
|---|---|---|---|
| Thế giới nhỏ, khoảng cách ngắn nhất trung bình (0,5) | **Đã phân tích; cần đồng bộ bản báo cáo cuối** | Script phân tích thành phần liên thông, khoảng cách trung bình và đối chứng ngẫu nhiên; số liệu hiện có trong [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`stats.json`](football_graph/clean_neo4j/stats.json) và [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md). | Giữ phương pháp, số liệu và giải thích nhất quán khi hoàn thiện báo cáo cuối; báo cáo hiện ghi thành phần lớn nhất 1.109 nút và khoảng cách trung bình 2,71 cạnh. |
| Xếp hạng nút, ví dụ PageRank (0,5) | **Đã làm** | PageRank được tính và xuất thành chỉ số từng nút; có bảng xếp hạng và biểu đồ. Xem [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`node_metrics.csv`](football_graph/clean_neo4j/node_metrics.csv), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md). | Chưa ghi nhận phần triển khai còn thiếu cho tiêu chí này; cần giữ kết quả và diễn giải đồng bộ trong báo cáo cuối. |
| Phát hiện cộng đồng và tìm hạt nhân (0,5) | **Đã làm** | Script tính Louvain, modularity và k-core; kết quả hiện có trong [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`stats.json`](football_graph/clean_neo4j/stats.json), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md). | Cần thống nhất phần diễn giải với báo cáo cuối; kết quả hiện ghi 28 cộng đồng, modularity 0,335 và k-core lớn nhất 19. |

## 3. Ứng dụng đồ thị tri thức — chọn chatbot hỏi đáp (4,5 điểm)

| Tiêu chí rubric | Trạng thái | Hiện có | Còn thiếu |
|---|---|---|---|
| Chọn SLM có không quá 9 tỷ tham số (1) | **Đã tích hợp bước đầu; chưa có báo cáo đánh giá** | Client gọi model qua endpoint tương thích OpenAI; mặc định dùng `qwen2.5:7b`, được dùng để phân loại intent và lấy tên thực thể. Xem [`llm.py`](football_graph/chatbot/llm.py), [`app.py`](football_graph/chatbot/app.py), [`hướng dẫn chatbot`](football_graph/chatbot/README.md). | Chưa ghi model card/phiên bản chính xác, lượng tử hóa và cấu hình chạy; chưa đánh giá khả năng hiểu tiếng Việt, độ đúng JSON, độ trễ và tài nguyên trên bộ câu hỏi/dữ liệu cố định. |
| Biểu diễn đồ thị tri thức và áp dụng RAG, ưu tiên GraphRAG (0,5) | **Một phần** | Dữ liệu được truy vấn từ Neo4j; chatbot lấy quan hệ, đường đi và thông tin nguồn làm căn cứ trả lời. Xem [`graph.py`](football_graph/chatbot/graph.py), [`app.py`](football_graph/chatbot/app.py). | Chưa có vector index hoặc truy xuất ngữ nghĩa trên tài liệu, nên chưa phải GraphRAG đầy đủ. Câu trả lời hiện được dựng từ mẫu trên kết quả Cypher, không do mô hình sinh nội dung. |
| Chatbot Multi-hop, biểu diễn đồ thị, thể hiện phân tích mạng và giao diện/số liệu (3) | **Một phần** | Có web UI, phân giải tên thực thể, trả trạng thái bằng chứng/nguồn, truy vấn quan hệ, CLB chung và đường đi ngắn nhất tối đa 4 cạnh. Xem [`app.py`](football_graph/chatbot/app.py), [`graph.py`](football_graph/chatbot/graph.py), [`llm.py`](football_graph/chatbot/llm.py), [`index.html`](football_graph/chatbot/static/index.html). | Chưa có sơ đồ trực quan đồ thị con/đường đi; chưa hiển thị rõ PageRank, cộng đồng và k-core trong giao diện. Chưa có bộ câu hỏi chuẩn để đo độ đúng câu trả lời, đường đi, nguồn và độ trễ. |

Hướng dẫn và mô tả chatbot: [`docs/CHATBOT.md`](docs/CHATBOT.md), [`football_graph/chatbot/README.md`](football_graph/chatbot/README.md). Có kiểm thử chức năng cho bộ phân tích intent, chuẩn hóa tên, nguồn và định dạng câu trả lời; các kiểm thử này **không** thay thế đánh giá chất lượng chatbot trên tập câu hỏi độc lập.

## 4. Slide, trình bày và báo cáo — 2 điểm

| Tiêu chí rubric | Trạng thái | Hiện có | Còn thiếu |
|---|---|---|---|
| Slide đẹp, phân tích rõ (0,5) | **Chưa thấy trong repository** | Chưa tìm thấy tệp `.ppt`, `.pptx` hoặc `.odp` trong repository. | Tạo slide nêu phiên bản dữ liệu, phương pháp, kết quả, ví dụ Multi-hop và giới hạn. |
| Trình bày tốt (0,5) | **Chưa thể xác nhận từ mã nguồn** | Repository không có bằng chứng để xác nhận chất lượng phần trình bày trực tiếp. | Phân công người trình bày, tập dượt và chuẩn bị demo ứng dụng trên Neo4j. |
| Báo cáo đầy đủ, rõ và đẹp (0,5) | **Có nội dung, chưa hoàn tất bản cuối đồng bộ** | Có mã phân tích và báo cáo kết quả tại [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md); có nội dung Typst tại [`ban-xem.typ`](football_graph/bao_cao_typst/ban-xem.typ). | `ban-xem.typ` còn ghép chương cũ; PDF `chuong-5-7.pdf` thuộc phiên bản cũ. Cần rà soát các chương theo bộ dữ liệu chính, biên dịch một PDF hoàn chỉnh và kiểm tra số liệu/hình/nguồn. Xem [`DATASETS.md`](docs/DATASETS.md). |
| Trả lời câu hỏi của giảng viên (0,5) | **Chưa thể xác nhận từ mã nguồn** | Chưa có bằng chứng trong repository để xác nhận phần trả lời vấn đáp. | Chuẩn bị câu trả lời về chất lượng dữ liệu, nguồn, truy vấn Multi-hop, giới hạn và cách đánh giá; nội dung này cần được kiểm chứng khi bảo vệ. |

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
