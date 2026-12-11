# Tiến độ đồ án cuối kỳ

Cập nhật mục chatbot và các việc ưu tiên liên quan ngày **11/12/2026**. Các mục còn lại ghi nhận tiến độ ngày **06/12/2026**.

Đối chiếu theo [`Finals-Rubric.md`](Finals-Rubric.md). Tệp rubric chỉ được đọc, không chỉnh sửa. Các trạng thái dưới đây ghi nhận bằng chứng đang có trong repository, không phải dự đoán điểm.

## Tóm tắt

- **Đã có:** snapshot sạch 1.130 nút/13.380 quan hệ, pipeline thu thập và trích xuất, phân tích mạng, GraphRAG thử nghiệm và chatbot nhiều bước; có báo cáo pilot SLM/QA và PDF Typst đã biên dịch. Xem [`docs/DATASETS.md`](docs/DATASETS.md), [`docs/SLM_GRAPHRAG.md`](docs/SLM_GRAPHRAG.md) và [`baocao-final/baocao/main.pdf`](baocao-final/baocao/main.pdf).
- **Còn thiếu quan trọng:** đánh giá độc lập quy mô lớn cho độ chính xác toàn đồ thị; mở rộng corpus GraphRAG và tập test; tạo slide và tập dượt bảo vệ; giải quyết chênh lệch số Louvain giữa báo cáo phân tích Markdown và báo cáo Typst.
- **Bộ dữ liệu cần dùng thống nhất:** [`football_graph/cleaned_2026_11_09/`](football_graph/cleaned_2026_11_09/) — **1.130 nút, 13.380 quan hệ, 15 loại quan hệ**. Không trộn số liệu của các phiên bản khác; xem [`docs/DATASETS.md`](docs/DATASETS.md).

## 1. Làm giàu và phân tích dữ liệu — 2 điểm

| Tiêu chí rubric | Trạng thái | Hiện có | Việc còn thiếu |
|---|---|---|---|
| Thu thập, lựa chọn dữ liệu văn bản để làm giàu (0,5) | **Đã có pipeline; cần chốt phạm vi báo cáo** | Pipeline chọn trang hạt giống liên quan bóng đá Việt Nam, thu thập Wikipedia tiếng Việt/Anh và lưu nội dung cùng revision, metadata, chuyển hướng, liên kết ngôn ngữ. Minh chứng: [`collect_wikipedia.py`](football_graph/collect_wikipedia.py), [`pipeline.py`](football_graph/pipeline.py), [`wiki_client.py`](football_graph/wiki_client.py), [`PIPELINE.md`](football_graph/PIPELINE.md). | Chốt phạm vi nguồn và dùng nhất quán hai CSV của snapshot `cleaned_2026_11_09` trong báo cáo; không gộp kết quả pipeline ứng viên với các snapshot khác. |
| Mô hình nhận dạng thực thể/nút (0,5) | **Có baseline dựa trên cấu trúc và luật** | Phân loại nút từ Infobox/trang Wikipedia; phân giải trang đích theo redirect và liên kết ngôn ngữ, không gộp tên bằng so khớp gần đúng. Minh chứng: [`build_dataset.py`](football_graph/build_dataset.py), [`resolve_entities.py`](football_graph/resolve_entities.py). | Chưa có mô hình NER học máy được đánh giá; phương pháp dựa vào wikilink có thể bỏ sót tên chỉ xuất hiện trong văn bản thuần hoặc để lại trường hợp chưa rõ loại. |
| Mô hình nhận dạng quan hệ/cạnh (0,5) | **Có baseline Infobox và NLP theo luật** | Các trường Infobox được ánh xạ thành quan hệ có kiểu; bộ luật NLP tìm sự kiện trong phần sự nghiệp, xác định vai trò chủ thể–đối tượng và đưa kết quả chưa chắc chắn vào hàng chờ. Minh chứng: [`extract_relations.py`](football_graph/extract_relations.py), [`build_dataset.py`](football_graph/build_dataset.py), [`PIPELINE.md`](football_graph/PIPELINE.md). | Chưa có đánh giá độc lập cho độ đúng của hai đầu thực thể, nhãn/chiều quan hệ, thời gian và nguồn; các ứng viên NLP cần được duyệt trước khi nhập. |
| Phương án đánh giá chất lượng đồ thị (0,5) | **Có kiểm tra toàn vẹn và công cụ audit; chưa có đánh giá độc lập trên snapshot chính** | Có đối chiếu dữ liệu Neo4j với CSV và công cụ lấy mẫu phát biểu Infobox/NLP để người đánh giá chấm precision cùng khoảng tin cậy Wilson 95%. Minh chứng: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`evaluate_extraction.py`](football_graph/evaluate_extraction.py). | Chưa có kết quả audit đã gán nhãn cho đúng snapshot `cleaned_2026_11_09`; kiểm tra cấu trúc không chứng minh độ chính xác nội dung. Recall/F1 chỉ phù hợp khi có corpus câu được gán nhãn đầy đủ. |

## 2. Thuật toán phân tích mạng xã hội — 1,5 điểm

| Tiêu chí rubric | Trạng thái | Hiện có | Việc còn thiếu |
|---|---|---|---|
| Thế giới nhỏ, khoảng cách ngắn nhất trung bình (0,5) | **Đã phân tích; cần lưu vết đối chứng** | Thành phần lớn nhất có 1.109/1.130 nút, khoảng cách trung bình 2,713; báo cáo Typst còn so sánh năm đồ thị ngẫu nhiên cùng quy mô (2,641). Minh chứng: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md), [`31.typ`](baocao-final/baocao/chuong3/31.typ). | Lưu script/kết quả tái lập đối chứng G(n,m) và giữ cách tính, snapshot, số liệu thống nhất giữa báo cáo. |
| Xếp hạng nút, ví dụ PageRank (0,5) | **Đã làm** | PageRank được tính bằng NetworkX, lưu vào thuộc tính nút; bảng xếp hạng có trong báo cáo cuối. Minh chứng: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md), [`32.typ`](baocao-final/baocao/chuong3/32.typ). | Không còn thiếu cho phép tính PageRank; có thể bổ sung bảng/chỉ số vào giao diện chatbot (thuộc yêu cầu 3c). |
| Phát hiện cộng đồng và tìm hạt nhân (0,5) | **Đã có; cần đối chiếu số Louvain** | Mã phân tích tính Louvain và k-core; thống kê snapshot ghi 29 cộng đồng, modularity 0,3327, k-core 19. Minh chứng: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md), [`stats.json`](football_graph/clean_neo4j/stats.json), [`33.typ`](baocao-final/baocao/chuong3/33.typ). | `BAO_CAO.md` hiện ghi 28 cộng đồng/modularity 0,335, khác `stats.json` và Typst (29/0,3327); chạy lại cùng phiên bản/môi trường, rồi đồng bộ báo cáo Markdown. |

## 3. Ứng dụng đồ thị tri thức — chọn chatbot hỏi đáp (4,5 điểm)

| Tiêu chí rubric | Trạng thái | Hiện có | Việc còn thiếu |
|---|---|---|---|
| Chọn SLM có không quá 9 tỷ tham số (1) | **Đã chọn và chạy pilot** | Đã thử Qwen2.5-7B-Instruct Q2_K với E5. Báo cáo ghi cấu hình, checksum, số đo tài nguyên và độ trễ. Đã chấm pilot trích xuất trên 18 đoạn kiểm thử. [Giai đoạn 1](docs/SLM_GRAPHRAG_PHASE1.md) · [Báo cáo trích xuất](evaluation/phase6/extraction_report.json). | Mở rộng tập kiểm thử độc lập cho văn bản dài, tên mơ hồ và các loại quan hệ còn ít mẫu. Đo lại nếu đổi mô hình hoặc môi trường chạy. |
| Biểu diễn đồ thị tri thức và áp dụng RAG, ưu tiên GraphRAG (0,5) | **Đã có GraphRAG và cấu hình corpus đầy đủ** | Truy xuất kết hợp E5, chỉ mục văn bản và vector Neo4j, cùng đường đi có nguồn cho từng cạnh. Corpus đầy đủ `vnfootball_rag_v1_full` có **555 tài liệu, 5.698 đoạn và 13 cạnh đã đối chiếu** tới trường Infobox. Benchmark Giai đoạn 6 dùng `vnfootball_rag_v1_phase5` với **5 tài liệu, 47 đoạn và 9 cạnh đã đối chiếu**. [Corpus đầy đủ](docs/SLM_GRAPHRAG_PHASE5.md) · [Cấu hình benchmark](docs/SLM_GRAPHRAG_PHASE6.md). | Đối chiếu thêm cạnh phục vụ các đường đi còn thiếu dẫn chứng và chạy lại benchmark trên corpus đầy đủ. |
| Chatbot Multi-hop, biểu diễn đồ thị, thể hiện phân tích mạng và giao diện/số liệu (3) | **Đã đưa đồ thị con tương tác lên GitHub và bổ sung QA 3-hop** | Hai chế độ **Tự động** và **Chỉ dẫn chứng (1–3 hop)** hiển thị đồ thị con dưới câu trả lời. Giao diện hỗ trợ chọn đường đi, xem nguồn khi có và tra PageRank, hạng PageRank, cộng đồng Louvain, k-core theo nút. Pilot ghi nhận **22/24 câu đúng**, gồm **6/6 câu đủ bằng chứng**, với Recall@6 nguồn **100%**. Tập QA bổ sung có 6 ca 3-hop có đáp án và 3 ca ngoài khoảng năm. [Giao diện](football_graph/chatbot/static/answer-graph.js) · [Báo cáo pilot](evaluation/phase6/qa_report.json) · [Tập QA 3-hop](evaluation/phase6/qa_3hop_cases.json). | Tăng độ phủ dẫn chứng của corpus đang phục vụ và chạy lại benchmark. |

**Trạng thái trên GitHub ngày 11/12/2026.** Đã push đồ thị con tương tác lên nhánh `feature/slm-graphrag-integrated` tại commit [`9b4993a`](https://github.com/CuoqTr/vietnam-football-knowledge-graph/commit/9b4993a709bdb6fb9fcb7e621fa02eb3e456d5fd). Commit gồm `answer-graph.js`, `answer-graph.css`, phần tích hợp giao diện và API chỉ số nút.

**Kết quả từ bản clone sạch của commit `9b4993a` với corpus `vnfootball_rag_v1_full`**

- Cả **Tự động** và **Chỉ dẫn chứng** đều hiển thị ca 3-hop trên Chrome với 4 nút, 3 cạnh đúng chiều, trích đoạn và liên kết phiên bản Wikipedia cho từng cạnh. Khi chọn nút, giao diện hiển thị PageRank, hạng PageRank, cộng đồng Louvain và k-core.
- Chế độ **Tự động** chuyển được giữa hai đường đi trả về từ hồ sơ Neo4j. Hai tệp JS và CSS đều trả HTTP 200. Kiểm tra Chrome hoàn tất với `PASS` và không ghi nhận lỗi JavaScript.
- Bộ hồi quy `scripts/check_phase5.py` hoàn tất **23 ca HTTP**. Hai bộ kiểm thử Python trả `Ran 29 tests … OK` và `Ran 10 tests … OK`. Checkout vẫn sạch sau khi kiểm tra.

**Kết quả tập QA 3-hop bổ sung.** Ba đường đi từ Tổng cục Đường sắt, Thể Công – Viettel và Sài Gòn có biến thể tên, năm trong câu hỏi hoặc trong tham số API, cùng các ca đối chứng ngoài khoảng năm. Nguồn chuẩn của 9 cạnh ghi revision Wikipedia và trích đoạn của hai trường Infobox. Bộ kiểm thử chạy với dữ liệu dẫn chứng chuẩn, kiểm tra 9 ca ở chế độ **Chỉ dẫn chứng** và 6 ca có năm trong câu hỏi ở chế độ **Tự động**. Bộ hồi quy Python sau khi thêm QA trả `Ran 32 tests … OK` và `Ran 10 tests … OK`. Corpus đang phục vụ `vnfootball_rag_v1_full` có 0/9 cạnh mới và trả `insufficient_evidence` cho cả 6 ca dương tính. [Ca QA](evaluation/phase6/qa_3hop_cases.json) · [Nguồn chuẩn](evaluation/phase6/qa_3hop_gold_sources.json) · [Kiểm thử QA](tests/test_qa_3hop.py).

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
- Thực hiện audit độc lập trên đúng snapshot `cleaned_2026_11_09`: lấy mẫu phát biểu có nguồn, đối chiếu thực thể, chiều, loại quan hệ, thời gian và bằng chứng; lưu nhãn, cỡ mẫu và sai lệch.
- Báo precision cùng khoảng tin cậy cho các mẫu đã chấm; chỉ báo recall/F1 khi có corpus câu liên quan được gán nhãn đầy đủ. Không lấy kiểm thử cấu trúc làm bằng chứng độ chính xác toàn graph.
- Tái lập đối chứng thế giới nhỏ và chạy lại Louvain cùng phiên bản/môi trường; cập nhật thống nhất `stats.json`, `BAO_CAO.md` và báo cáo Typst.

### Ưu tiên 2 — Hoàn thiện và đánh giá chatbot

1. [x] **Hoàn tất bản nộp trên GitHub.** Đã push commit `9b4993a` và kiểm tra đạt cả hai chế độ từ bản clone sạch.
2. [x] **Mở rộng tập QA độc lập.** Đã bổ sung 6 ca 3-hop có đáp án và 3 ca đối chứng ngoài khoảng năm, kèm biến thể tên, đường đi và nguồn chuẩn cho từng cạnh. Kiểm thử hai chế độ với bộ dẫn chứng chuẩn đã đạt. [Ca QA](evaluation/phase6/qa_3hop_cases.json) · [Nguồn chuẩn](evaluation/phase6/qa_3hop_gold_sources.json).
3. [ ] **Mở rộng độ phủ dẫn chứng và đo lại.** Ưu tiên đối chiếu các cạnh còn thiếu trên những đường đi đã có trong tập QA. Chạy benchmark với `vnfootball_rag_v1_full` và báo độ đúng theo nhóm hop, độ đúng của đường đi, Recall@6 nguồn và độ trễ trung vị/P95. Lưu phiên bản corpus, checksum, mô hình, prompt và cấu hình máy cho lần chạy mới.

### Ưu tiên 3 — Hoàn thiện sản phẩm nộp

- Tạo slide và tập dượt kịch bản demo chatbot trên snapshot Neo4j đã chốt.
- Rà soát PDF cuối và đồng bộ báo cáo phân tích Markdown còn khác số Louvain; giữ rõ ranh giới giữa báo cáo hiện hành và các bản Typst cũ.
- Chuẩn bị câu trả lời về giới hạn dữ liệu, nguồn Wikipedia, chất lượng trích xuất, thiết kế truy vấn và kết quả đánh giá.

## Kiểm chứng đã có trong repository

- Snapshot chính có 1.130 nút/13.380 quan hệ; mã phân tích, thống kê và mô tả bộ dữ liệu: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`stats.json`](football_graph/clean_neo4j/stats.json), [`DATASETS.md`](docs/DATASETS.md).
- PageRank, Louvain, k-core và chỉ số thành phần được tính bằng NetworkX; báo cáo hiện hành và tài liệu Markdown cần được đồng bộ: [`analyze_clean.py`](football_graph/clean_neo4j/analyze_clean.py), [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md), [`31.typ`](baocao-final/baocao/chuong3/31.typ), [`33.typ`](baocao-final/baocao/chuong3/33.typ).
- GraphRAG có E5, truy xuất Neo4j, nguồn cho từng cạnh và đánh giá QA pilot; chatbot/API và hướng dẫn: [`app.py`](football_graph/chatbot/app.py), [`neo4j_store.py`](slm_graphrag/retrieval/neo4j_store.py), [`SLM_GRAPHRAG.md`](docs/SLM_GRAPHRAG.md), [`qa_report.json`](evaluation/phase6/qa_report.json).
- Kiểm thử tự động và kết quả trích xuất/QA có lưu; tiếp tục tăng cỡ mẫu và độ phủ trước khi kết luận chất lượng tổng quát: [`check_graphrag.ps1`](scripts/check_graphrag.ps1), [`test_chatbot.py`](football_graph/test_chatbot.py), [`protocol.md`](evaluation/phase6/protocol.md), [`Giai đoạn 6`](docs/SLM_GRAPHRAG_PHASE6.md).
