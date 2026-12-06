# Giai đoạn 6 SLM–GraphRAG

Để mở chatbot và duyệt sáu giai đoạn bằng một quy trình chung, dùng [hướng dẫn tổng hợp](SLM_GRAPHRAG.md).

## Cấu hình đánh giá

Lượt chạy ngày 06/12/2026 dùng snapshot `vn_football_clean_20261109` gồm 1.130 nút và 13.380 cạnh. Corpus truy xuất `vnfootball_rag_v1_phase5` có 5 tài liệu, 47 đoạn và 9 quan hệ đã đối chiếu. Qwen2.5-7B-Instruct Q2_K chạy qua llama.cpp trên loopback. Truy xuất dùng E5 và Neo4j. Báo cáo máy đọc ghi checksum hai CSV, corpus, prompt, weights và mã thực thi để nhận diện chính xác bản đã đo. Thư mục gốc của lượt chạy không có commit SHA riêng.

Tập trích xuất có 18 đoạn thuộc 17 bài, tách theo page ID khỏi các mẫu phát triển và corpus thí điểm. Bộ hỏi đáp có 4 câu dev và 24 câu test. Nhãn tham chiếu được đối chiếu với snapshot và trích đoạn gốc trước lượt chạy. Nhóm có thể dùng hướng dẫn chấm để gán nhãn chéo trước khi công bố độ chính xác tổng quát. [Quy trình chấm](../evaluation/phase6/protocol.md)

## Kết quả trích xuất

| Thành phần | Precision | Recall | F1 |
|---|---:|---:|---:|
| Nhận dạng thực thể | 94,74% | 100% | 97,30% |
| Quan hệ do Qwen trích xuất, cả tập | 72,22% | 86,67% | 78,79% |
| Quan hệ Qwen sau kiểm tra tự động, cả tập | 92,86% | 86,67% | 89,66% |
| Qwen, chỉ các ca Infobox | 81,25% | 86,67% | 83,87% |
| Baseline luật, cùng các ca Infobox | 87,50% | 93,33% | 90,32% |

Cả 18 phản hồi Qwen hợp lệ theo schema. Liên kết đúng **31/35** tên có ID tham chiếu. Điểm quan hệ yêu cầu đúng cả hai ID, loại và hai mốc năm. Bộ kiểm tra giữ đúng 13 trên 14 quan hệ còn lại. Trong ca X18, trường `managerclubs` ghi chức **chủ tịch**, nhưng cả luật lẫn Qwen trả `HEAD_COACH_OF`. Ở ca X12, mô hình điền năm kết thúc cho một nhiệm kỳ nguồn chỉ ghi năm bắt đầu. Ca X09 mất ID CLB khi liên kết tên Bà Rịa Vũng Tàu. Lượt chạy sinh 19 ứng viên ở trạng thái chờ duyệt để kiểm tra các lỗi ngữ nghĩa và định danh này. [Số liệu trích xuất](../evaluation/phase6/extraction_report.json) · [Ứng viên từng ca](../evaluation/phase6/extraction_candidates.jsonl)

## Kết quả hỏi đáp

| Cấu hình | Đúng trên 24 câu test | Câu có đủ bằng chứng | Xử lý đúng thiếu hoặc mơ hồ | Recall@6 nguồn | Trung vị / P95 |
|---|---:|---:|---:|---:|---:|
| SLM thuần | 13/24 | 0/6 | 13/18 | 0% | 2,10 / 10,80 giây |
| RAG văn bản | 13/24 | 0/6 | 13/18 | 66,67% | 3,93 / 26,24 giây |
| GraphRAG, cùng prompt so sánh | 19/24 | 4/6 | 15/18 | 100% | 2,62 / 19,18 giây |
| API chatbot đang chạy | 22/24 | 6/6 | 16/18 | 100% | 0,63 / 5,95 giây |

API đạt **6/7** ở nhóm 1-hop, **5/5** ở nhóm 2-hop, **4/5** ở nhóm 3-hop và **7/7** ở nhóm câu thiếu dữ liệu hoặc tên mơ hồ. Cả **28/28** phản hồi dev và test hợp lệ theo hợp đồng. Tất cả đường đi được trả đều có đúng hướng, mốc năm và trích đoạn tương ứng với từng cạnh. Ba cấu hình so sánh và API đều hoàn tất lượt test với 0 lỗi vận hành. Bộ hồi quy riêng vượt qua 38 bài kiểm thử Python và 19 ca HTTP.

- **Định danh CLB.** Q06 và Q13 ghi “Vissai Ninh Bình”, đúng như nhãn trong nguồn. Đồ thị lưu tên “Xi măng The Vissai Ninh Bình”. API yêu cầu làm rõ tên trong hai ca này, nên chấm sai trạng thái chuẩn là thiếu bằng chứng trong corpus đang phục vụ.
- **Độ phủ.** Bảy câu test có ít nhất một đường tham chiếu trong corpus lớn nhưng thiếu cạnh đã đối chiếu ở corpus Giai đoạn 5. Năm câu 3-hop trong tập test đều kiểm tra điều kiện từ chối hoặc độ phủ. Ca 3-hop dương tính đi qua U-19 Việt Nam thuộc tập dev và trả đủ ba nguồn.
- **Sinh đáp án.** GraphRAG tìm được nguồn chuẩn ở cả sáu câu trả lời được. Khi yêu cầu Qwen sinh JSON theo prompt so sánh, mô hình từ chối nhầm hai câu có năm. API dựng câu từ các cạnh đã kiểm tra, nên trả đúng cả sáu câu.
- **Vận hành.** Số đo trên máy chạy thực nghiệm, với Qwen nạp sẵn, một slot và context 4.096 token. RTX 2050 ghi 2.360 MiB VRAM đã dùng tại thời điểm lấy mẫu. Peak Working Set quan sát được khoảng 1.909 MiB cho llama-server, 721 MiB cho Python phục vụ API và 366 MiB cho Neo4j.

Quy mô hiện tại phù hợp để xác minh pilot và chỉ ra lỗi cụ thể. Đánh giá trên nhiều CLB, nhiều cách gọi và nhiều đường 3-hop dương tính cần các nhãn độc lập được người thứ hai đối chiếu. [Báo cáo hỏi đáp](../evaluation/phase6/qa_report.json) · [Kết quả từng ca](../evaluation/phase6/qa_results.jsonl)

## Tệp đối chiếu

- [Nhãn kiểm thử trích xuất](../evaluation/phase6/extraction_test.json), [phản hồi gốc của mô hình](../evaluation/phase6/extraction_model_outputs.jsonl) và [kết quả liên kết](../evaluation/phase6/extraction_entities.jsonl).
- [Câu hỏi có nhãn](../evaluation/phase6/qa_cases.json), [17 cạnh tham chiếu kèm revision và trường nguồn](../evaluation/phase6/qa_gold_sources.json) và [mẫu cấu hình phần cứng](../evaluation/phase6/environment.json).
- Gói `runtime/phase6/phase6-corpora.zip` có SHA-256 `7f824a303bfc8ca87f69908fb1f578e61abebcec7f78a1edcf2d3fd86087ec98`. Giải nén vào gốc dự án để khôi phục đường dẫn tương đối của corpus và tokenizer.

## Chạy lại trên máy nhóm

Đặt PowerShell tại thư mục gốc dự án. Môi trường chạy dùng Python 3.14, Java 21 và Neo4j Community 5.26. Gói corpus chứa hai bản corpus có checksum và tokenizer. Đặt tệp ONNX tại `runtime/phase1/e5/model_qint8_avx512_vnni.onnx` và dùng đúng tệp GGUF có SHA-256 trong báo cáo. Cách khởi động Qwen và Neo4j trên máy hiện tại nằm trong [Giai đoạn 4](SLM_GRAPHRAG_PHASE4.md#khởi-động-lại). Cấu hình trên máy nhóm có thể dùng đường dẫn Java ASCII với tùy chọn `-JavaExe`.

```powershell
python -m venv .venv
$env:WITH_EXTENSION = '0'
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements-graphrag.txt -r football_graph/chatbot/requirements.txt
& $python -X utf8 -m slm_graphrag.corpus verify --tokenizer runtime/phase1/e5/tokenizer.json --output runtime/phase2/vnfootball_rag_v1
& $python -X utf8 -m slm_graphrag.corpus.phase5
```

Với Neo4j mới đã bật Bolt, nhập CSV vào database thử nghiệm trước khi nạp corpus. Script dưới đây cũng xác minh dữ liệu đọc lại và ghi kết quả NetworkX vào thư mục runtime. Có thể bỏ qua lần nhập CSV nếu health báo đủ 1.130 nút và 13.380 cạnh đúng snapshot.

```powershell
$env:GRAPHRAG_BACKEND = 'neo4j'
$env:GRAPHRAG_NEO4J_URI = 'bolt://127.0.0.1:7688'
$env:NEO4J_URI = $env:GRAPHRAG_NEO4J_URI
$env:GRAPHRAG_CORPUS_DIR = (Resolve-Path 'runtime/phase5/vnfootball_rag_v1_phase5').Path
& $python -m pip install -r requirements-analysis.txt
& $python -X utf8 football_graph/clean_neo4j/analyze_clean.py --uri $env:NEO4J_URI --out runtime/phase6/baseline
& $python -X utf8 -m slm_graphrag.retrieval import --corpus $env:GRAPHRAG_CORPUS_DIR
.\scripts\start_graphrag.ps1
```

Nếu Neo4j bật xác thực, dùng các biến `NEO4J_USER` và `NEO4J_PASSWORD` cho backend/API nhập baseline, cùng `GRAPHRAG_NEO4J_USER` và `GRAPHRAG_NEO4J_PASSWORD` cho kho dẫn chứng. Trên đường dẫn máy khác, cập nhật `$weights` tương ứng. Trong PowerShell thứ hai, chạy với endpoint Qwen cục bộ đã nạp model và chọn đường dẫn đầu ra mới mỗi lần.

```powershell
$python = '.\.venv\Scripts\python.exe'
$weights = 'runtime/phase1/models/qwen2.5-7b-instruct-q2_k.gguf'
& $python -X utf8 -m unittest discover -s tests
& $python -X utf8 scripts/check_phase5.py --url http://127.0.0.1:8000
& $python -X utf8 -m slm_graphrag.extraction --cases evaluation/phase6/extraction_test.json --output runtime/phase6/extraction-recheck --weights $weights
& $python -X utf8 -m slm_graphrag.evaluate --api-url http://127.0.0.1:8000 --output runtime/phase6/qa-recheck --weights $weights
```

Các lệnh tự tạo log từng mẫu và báo cáo JSON. Lượt trích xuất chỉ sinh dữ liệu hàng chờ. Script đánh giá hỏi đáp đọc Neo4j và ghi kết quả vào thư mục đầu ra.
