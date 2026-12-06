# Giai đoạn 5 SLM–GraphRAG

Quy trình duyệt cùng dữ liệu, mô hình và báo cáo các giai đoạn nằm ở [hướng dẫn chung](SLM_GRAPHRAG.md).

## Chạy thử

Mở [chatbot trên cổng 8000](http://127.0.0.1:8000/). Chế độ **Tự động** ưu tiên các kết quả đã đối chiếu nguồn. Với câu hỏi thời gian, khi corpus chưa đủ bằng chứng, chế độ này tra cứu tiếp hồ sơ Neo4j và ghi rõ các mốc chưa xác định. Chế độ **Chỉ dẫn chứng (1–3 hop)** yêu cầu bằng chứng cho từng cạnh.

| Câu hỏi | Kết quả trong dữ liệu hiện tại |
|---|---|
| Nguyễn Văn Quyết thi đấu cho Viettel từ năm nào đến năm nào? | 2008–2010, một cạnh và trích đoạn nguồn. |
| Chu Đình Nghiêm dẫn dắt CLB Hà Nội từ năm nào đến năm nào? | 2016–2021, với vai trò HLV trưởng. |
| Năm 2018, ai từng làm HLV trưởng cho CLB Hà Nội? | Chu Đình Nghiêm trong phạm vi bằng chứng hiện có. |
| Nguyễn Văn Quyết thi đấu cho Hà Nội từ năm nào? | Bắt đầu năm 2010, chưa rõ năm kết thúc. |
| Nguyễn Tiến Linh từng thi đấu cho các CLB nào, từ năm nào đến năm nào? | Chế độ Tự động hiển thị hồ sơ và đánh dấu thời gian chưa xác định. Chế độ dẫn chứng báo thiếu bằng chứng. |
| Những cầu thủ nào từng thuộc cùng một cấp đội tuyển với một cầu thủ từng thi đấu cho Hải Phòng? | Đường đi Hải Phòng ← Trịnh Hoa Hùng → U-19 Việt Nam ← Nguyễn Trọng Huy, với ba trích đoạn. Hai khoảng ở U-19 Việt Nam được hiển thị riêng. |

Bộ lọc một năm chỉ nhận bản ghi có đủ năm bắt đầu và kết thúc bao gồm năm được hỏi. Với mẫu 3-hop, điều kiện năm áp dụng cho cả ba cạnh. Các năm được tính theo độ phân giải của nguồn, thường là năm dương lịch. Một bản ghi mở thiếu năm kết thúc vẫn có thể xuất hiện trong câu hỏi lịch sử chung.

## Nạp và khởi động ở cổng 8000

Neo4j dùng cổng Bolt 7688 như Giai đoạn 4. Nếu Neo4j hoặc Qwen chưa chạy, dùng hướng dẫn trong [Giai đoạn 4](SLM_GRAPHRAG_PHASE4.md#khởi-động-lại). Chạy các lệnh sau từ PowerShell.

```powershell
Set-Location -LiteralPath 'C:\Mạng XH'
$env:GRAPHRAG_BACKEND = 'neo4j'
$env:GRAPHRAG_NEO4J_URI = 'bolt://127.0.0.1:7688'
$env:NEO4J_URI = $env:GRAPHRAG_NEO4J_URI
.\.venv\Scripts\python.exe -X utf8 -m slm_graphrag.corpus.phase5
$env:GRAPHRAG_CORPUS_DIR = (Resolve-Path 'runtime/phase5/vnfootball_rag_v1_phase5').Path
.\.venv\Scripts\python.exe -X utf8 -m slm_graphrag.retrieval import --corpus $env:GRAPHRAG_CORPUS_DIR
.\.venv\Scripts\python.exe -X utf8 -m uvicorn football_graph.chatbot.app:app --host 127.0.0.1 --port 8000
```

`vnfootball_rag_v1_phase5` chứa 5 tài liệu, 47 đoạn và 9 quan hệ đã kiểm tra đúng revision, vai trò, CLB hoặc cấp đội tuyển và giá trị thời gian. Import dùng namespace riêng. Hàng chờ ứng viên Giai đoạn 3 vẫn được xử lý theo quy trình duyệt của giai đoạn đó.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests
.\.venv\Scripts\python.exe -X utf8 scripts\check_phase5.py --url http://127.0.0.1:8000
```

Kiểm thử HTTP kiểm tra schema v1.0, từng nguồn và hướng của đường đi, phạm vi năm, thời gian thiếu, giới hạn số hop và các ca hồi quy 2-hop.
