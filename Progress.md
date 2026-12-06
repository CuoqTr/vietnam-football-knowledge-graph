# Tiến độ đồ án cuối kỳ

Cập nhật: **06/12/2026**

Đối chiếu theo [`Finals-Rubric.md`](Finals-Rubric.md). Tệp rubric chỉ được đọc, không chỉnh sửa. Các trạng thái dưới đây ghi nhận bằng chứng đang có trong repository, không phải dự đoán điểm.

## Tóm tắt

- **Đã có:** snapshot sạch 1.130 nút/13.380 quan hệ, pipeline thu thập và trích xuất, phân tích mạng, GraphRAG thử nghiệm và chatbot nhiều bước; có báo cáo pilot SLM/QA và PDF Typst đã biên dịch. Xem [`docs/DATASETS.md`](docs/DATASETS.md), [`docs/SLM_GRAPHRAG.md`](docs/SLM_GRAPHRAG.md) và [`baocao-final/baocao/main.pdf`](baocao-final/baocao/main.pdf).
- **Còn thiếu quan trọng:** đánh giá độc lập quy mô lớn cho độ chính xác toàn đồ thị; mở rộng corpus GraphRAG và tập test; đưa trực quan hóa/metrics vào giao diện chatbot; tạo slide và tập dượt bảo vệ; giải quyết chênh lệch số Louvain giữa báo cáo phân tích Markdown và báo cáo Typst.
- **Bộ dữ liệu cần dùng thống nhất:** [`football_graph/cleaned_2026_11_09/`](football_graph/cleaned_2026_11_09/) — **1.130 nút, 13.380 quan hệ, 15 loại quan hệ**. Không trộn số liệu của các phiên bản khác; xem [`docs/DATASETS.md`](docs/DATASETS.md).

## 1. Làm giàu và phân tích dữ liệu — 2 điểm

| Tiêu chí rubric | Trạng thái | Hiện có | Việc còn thiếu |
|---|---|---|---|
| Thu thập, lựa chọn dữ liệu văn bản để làm giàu (0,5) | **Đã làm; phạm vi cần được giữ nhất quán** | Pipeline lấy trang Wikipedia tiếng Việt/Anh, lưu revision và metadata; bộ sạch dùng trong báo cáo có 1.130 nút, 13.380 cạnh. Minh chứng: [`collect_wikipedia.py`](football_graph/collect_wikipedia.py), [`PIPELINE.md`](football_graph/PIPELINE.md), [`DATASETS.md`](docs/DATASETS.md). | Duy trì snapshot/checksum thống nhất giữa báo cáo, Neo4j và corpus; nêu rõ phạm vi và giới hạn nguồn. |
| Mô hình nhận dạng thực thể/nút (0,5) | **Có baseline và pilot Qwen; cần mở rộng đánh giá** | Có nhận diện từ Infobox/wikilink, chuẩn hóa và phân giải định danh; pilot trên 18 đoạn ghi precision 94,74%, recall 100%, F1 97,30%. Minh chứng: [`extract_relations.py`](football_graph/extract_relations.py), [`resolve_entities.py`](football_graph/resolve_entities.py), [`extraction_report.json`](evaluation/phase6/extraction_report.json), [`Giai đoạn 6`](docs/SLM_GRAPHRAG_PHASE6.md). | Tăng tập kiểm thử độc lập, kiểm tra tên không có wikilink, bí danh và trường hợp trùng tên; báo lỗi theo nhóm thực thể. |
| Mô hình nhận dạng quan hệ/cạnh (0,5) | **Có baseline và pilot; chưa chứng minh chất lượng tổng quát** | Có trích xuất Infobox/luật và ứng viên Qwen; sau sàng lọc, F1 quan hệ pilot là 89,66%, còn ứng viên NLP chờ người duyệt. Minh chứng: [`extract_relations.py`](football_graph/extract_relations.py), [`evaluate_extraction.py`](football_graph/evaluate_extraction.py), [`extraction_report.json`](evaluation/phase6/extraction_report.json), [`PIPELINE.md`](football_graph/PIPELINE.md). | Gán nhãn độc lập theo loại quan hệ, chiều, hai đầu thực thể và thời gian; không nhập ứng viên chưa duyệt và chưa dùng kết quả pilot để khẳng định chất lượng toàn graph. |
| Phương án đánh giá chất lượng đồ thị (0,5) | **Có quy trình/pilot; chưa đánh giá độc lập toàn bộ graph** | Có script chấm và protocol cho bộ trích xuất; đánh giá hiện có dùng 18 đoạn, còn kiểm tra CSV/Neo4j chủ yếu xác nhận tính toàn vẹn kỹ thuật. Minh chứng: [`evaluate_extraction.py`](football_graph/evaluate_extraction.py), [`protocol.md`](evaluation/phase6/protocol.md), [`Giai đoạn 6`](docs/SLM_GRAPHRAG_PHASE6.md). | Lấy mẫu phân tầng từ đúng snapshot, có người gán nhãn độc lập; báo precision/recall/F1, cỡ mẫu và giới hạn cho quan hệ toàn đồ thị. |

## 2. Thuật toán phân tích mạng xã hội — 1,5 điểm

| Tiêu chí rubric | Trạng thái | Hiện có | Việc còn thiếu |
|---|---|---|---|
| Thế giới nhỏ, khoảng cách ngắn nhất trung bình (0,5) | **Đã phân tích; cần lưu vết đối chứng** | Thành phần lớn nhất có 1.109/1.130 nút, khoảng cách trung bình 2,713; báo cáo Typst còn so sánh năm đồ thị ngẫu nhiên cùng quy mô (2,641). Minh chứng: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md), [`31.typ`](baocao-final/baocao/chuong3/31.typ). | Lưu script/kết quả tái lập đối chứng G(n,m) và giữ cách tính, snapshot, số liệu thống nhất giữa báo cáo. |
| Xếp hạng nút, ví dụ PageRank (0,5) | **Đã làm** | PageRank được tính bằng NetworkX, lưu vào thuộc tính nút; bảng xếp hạng có trong báo cáo cuối. Minh chứng: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md), [`32.typ`](baocao-final/baocao/chuong3/32.typ). | Không còn thiếu cho phép tính PageRank; có thể bổ sung bảng/chỉ số vào giao diện chatbot (thuộc yêu cầu 3c). |
| Phát hiện cộng đồng và tìm hạt nhân (0,5) | **Đã có; cần đối chiếu số Louvain** | Mã phân tích tính Louvain và k-core; thống kê snapshot ghi 29 cộng đồng, modularity 0,3327, k-core 19. Minh chứng: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md), [`stats.json`](football_graph/clean_neo4j/stats.json), [`33.typ`](baocao-final/baocao/chuong3/33.typ). | `BAO_CAO.md` hiện ghi 28 cộng đồng/modularity 0,335, khác `stats.json` và Typst (29/0,3327); chạy lại cùng phiên bản/môi trường, rồi đồng bộ báo cáo Markdown. |

## 3. Ứng dụng đồ thị tri thức — chọn chatbot hỏi đáp (4,5 điểm)

| Tiêu chí rubric | Trạng thái | Hiện có | Việc còn thiếu |
|---|---|---|---|
| Chọn SLM có không quá 9 tỷ tham số (1) | **Đã chạy pilot; cần mở rộng đánh giá** | Đã thử Qwen2.5-7B-Instruct Q2_K với E5; ghi cấu hình, checksum và số đo tài nguyên/độ trễ. Pilot trích xuất có 18 đoạn và báo cáo metric. Minh chứng: [`run_phase1_pilot.py`](scripts/run_phase1_pilot.py), [`Giai đoạn 1`](docs/SLM_GRAPHRAG_PHASE1.md), [`extraction_report.json`](evaluation/phase6/extraction_report.json), [`Giai đoạn 6`](docs/SLM_GRAPHRAG_PHASE6.md). | Mở rộng holdout và chấm độc lập trên văn bản dài, tên mơ hồ, nhiều loại quan hệ; cập nhật lại số đo nếu đổi model/runtime. |
| Biểu diễn đồ thị tri thức và áp dụng RAG, ưu tiên GraphRAG (0,5) | **Đã có GraphRAG pilot; corpus còn hẹp** | Retrieval kết hợp E5, index văn bản/vector Neo4j và đường đi có nguồn cho từng cạnh; corpus hiện tại có 5 tài liệu, 47 đoạn, 9 quan hệ đã đối chiếu. Minh chứng: [`embedding.py`](slm_graphrag/retrieval/embedding.py), [`neo4j_store.py`](slm_graphrag/retrieval/neo4j_store.py), [`Giai đoạn 5`](docs/SLM_GRAPHRAG_PHASE5.md), [`Giai đoạn 6`](docs/SLM_GRAPHRAG_PHASE6.md). | Mở rộng corpus/coverage gap, thêm nguồn và loại quan hệ; đánh giá lại khi tăng độ phủ, không khái quát kết quả pilot cho toàn bộ graph. |
| Chatbot Multi-hop, biểu diễn đồ thị, thể hiện phân tích mạng và giao diện/số liệu (3) | **Multi-hop và đánh giá đã có; giao diện phân tích chưa đủ** | Chatbot có API tự động và chế độ dẫn chứng 1–3 hop; pilot test đạt 22/24, 6/6 câu đủ bằng chứng và Recall@6 nguồn 100%. Minh chứng: [`app.py`](football_graph/chatbot/app.py), [`temporal.py`](football_graph/chatbot/temporal.py), [`qa_report.json`](evaluation/phase6/qa_report.json), [`CHATBOT.md`](docs/CHATBOT.md), [`Giai đoạn 6`](docs/SLM_GRAPHRAG_PHASE6.md). | Thêm trực quan hóa đường đi/đồ thị con và PageRank, Louvain, k-core vào giao diện; mở rộng test, nhất là câu hỏi dương tính 3-hop và biến thể định danh. |

Hướng dẫn và mô tả chatbot: [`docs/CHATBOT.md`](docs/CHATBOT.md), [`football_graph/chatbot/README.md`](football_graph/chatbot/README.md), [`docs/SLM_GRAPHRAG.md`](docs/SLM_GRAPHRAG.md). Có kiểm thử chức năng và bộ QA pilot độc lập; quy mô hiện tại **chưa** đủ để suy rộng chất lượng chatbot ra ngoài snapshot/corpus đã chấm.

## 4. Slide, trình bày và báo cáo — 2 điểm

| Tiêu chí rubric | Trạng thái | Hiện có | Việc còn thiếu |
|---|---|---|---|
| Slide đẹp, phân tích rõ (0,5) | **Chưa có tệp trình chiếu trong repository** | Chưa tìm thấy `.ppt`, `.pptx` hoặc `.odp`; hiện có hướng dẫn trình bày/demo và script kiểm tra ứng dụng. Minh chứng hiện có cho demo (không phải slide): [`SLM_GRAPHRAG.md`](docs/SLM_GRAPHRAG.md), [`check_graphrag.ps1`](scripts/check_graphrag.ps1). | Tạo slide với snapshot, phương pháp, kết quả, ví dụ multi-hop, nguồn và giới hạn; kiểm tra số liệu khớp báo cáo cuối. |
| Trình bày tốt (0,5) | **Chưa thể xác nhận từ repository** | Có kịch bản demo, câu hỏi mẫu và bộ script kiểm tra hồi quy để hỗ trợ trình diễn. Minh chứng: [`SLM_GRAPHRAG.md`](docs/SLM_GRAPHRAG.md), [`check_graphrag.ps1`](scripts/check_graphrag.ps1). | Phân công người trình bày, tập dượt thời lượng và chạy demo trên môi trường nộp; chất lượng thuyết trình chỉ xác nhận được khi trình bày thực tế. |
| Báo cáo đầy đủ, rõ và đẹp (0,5) | **Đã có PDF cuối; còn một sai khác cần xử lý** | Báo cáo Typst đã biên dịch thành PDF; số liệu và phương pháp phân tích có mã nguồn/báo cáo đối chiếu. Minh chứng: [`main.typ`](baocao-final/baocao/main.typ), [`main.pdf`](baocao-final/baocao/main.pdf), [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md). | Đồng bộ số cộng đồng/modularity trong `BAO_CAO.md` với `stats.json` và báo cáo Typst; rà lại hình, nguồn và mọi bảng sau lần cập nhật số liệu. |
| Trả lời câu hỏi của giảng viên (0,5) | **Có nội dung chuẩn bị; chưa thể xác nhận phần trả lời trực tiếp** | Báo cáo có câu hỏi bảo vệ về độ đúng dữ liệu, thế giới nhỏ, PageRank và GraphRAG; có protocol và lỗi pilot để chuẩn bị trả lời. Minh chứng: [`54.typ`](baocao-final/baocao/chuong5/54.typ), [`protocol.md`](evaluation/phase6/protocol.md), [`Giai đoạn 6`](docs/SLM_GRAPHRAG_PHASE6.md). | Tập trả lời theo bằng chứng, giới hạn và metric; luyện phần hỏi đáp trực tiếp, không suy rộng từ tập pilot. |

## Việc cần làm tiếp theo

### Ưu tiên 1 — Chốt số liệu và đánh giá

- Đóng băng bộ `cleaned_2026_11_09` cùng checksum/phiên bản để báo cáo và chatbot cùng dùng một nguồn.
- Mở rộng đánh giá hiện có từ 18 đoạn sang mẫu phân tầng lớn hơn; ít nhất hai người đối chiếu thực thể, chiều, loại quan hệ, thời gian và nguồn.
- Báo precision/recall/F1 kèm cỡ mẫu và protocol phù hợp; lưu lỗi và giới hạn, không lấy kiểm thử cấu trúc làm bằng chứng độ chính xác toàn graph.
- Tái lập đối chứng thế giới nhỏ và chạy lại Louvain cùng phiên bản/môi trường; cập nhật thống nhất `stats.json`, `BAO_CAO.md` và báo cáo Typst.

### Ưu tiên 2 — Đánh giá SLM và chatbot

- Duy trì model ID, checksum, lượng tử hóa, cấu hình máy, prompt và bộ test cố định có đường đi/nguồn kỳ vọng.
- Mở rộng bộ QA hiện có (24 câu test), nhất là câu hỏi dương tính nhiều bước, bí danh và loại quan hệ còn ít đại diện.
- Mở rộng corpus GraphRAG hiện có (5 tài liệu, 47 đoạn) để giảm coverage gap; chấm lại độ đúng, đường đi, dẫn nguồn và độ trễ.
- Hoàn thiện trực quan hóa đồ thị con/đường đi và các chỉ số PageRank, cộng đồng, k-core trong giao diện chatbot.

### Ưu tiên 3 — Hoàn thiện sản phẩm nộp

- Tạo slide và tập dượt kịch bản demo chatbot trên snapshot Neo4j đã chốt.
- Rà soát PDF cuối và đồng bộ báo cáo phân tích Markdown còn khác số Louvain; giữ rõ ranh giới giữa báo cáo hiện hành và các bản Typst cũ.
- Chuẩn bị câu trả lời về giới hạn dữ liệu, nguồn Wikipedia, chất lượng trích xuất, thiết kế truy vấn và kết quả đánh giá.

## Kiểm chứng đã có trong repository

- Snapshot chính có 1.130 nút/13.380 quan hệ; mã phân tích, thống kê và mô tả bộ dữ liệu: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`stats.json`](football_graph/clean_neo4j/stats.json), [`DATASETS.md`](docs/DATASETS.md).
- PageRank, Louvain, k-core và chỉ số thành phần được tính bằng NetworkX; báo cáo hiện hành và tài liệu Markdown cần được đồng bộ: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md), [`31.typ`](baocao-final/baocao/chuong3/31.typ), [`33.typ`](baocao-final/baocao/chuong3/33.typ).
- GraphRAG có E5, truy xuất Neo4j, nguồn cho từng cạnh và đánh giá QA pilot; chatbot/API và hướng dẫn: [`app.py`](football_graph/chatbot/app.py), [`neo4j_store.py`](slm_graphrag/retrieval/neo4j_store.py), [`SLM_GRAPHRAG.md`](docs/SLM_GRAPHRAG.md), [`qa_report.json`](evaluation/phase6/qa_report.json).
- Kiểm thử tự động và kết quả trích xuất/QA có lưu; tiếp tục tăng cỡ mẫu và độ phủ trước khi kết luận chất lượng tổng quát: [`check_graphrag.ps1`](scripts/check_graphrag.ps1), [`test_chatbot.py`](football_graph/test_chatbot.py), [`protocol.md`](evaluation/phase6/protocol.md), [`Giai đoạn 6`](docs/SLM_GRAPHRAG_PHASE6.md).
