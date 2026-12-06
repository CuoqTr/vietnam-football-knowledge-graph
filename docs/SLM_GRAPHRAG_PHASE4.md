# Giai đoạn 4 SLM–GraphRAG

Để khởi động bản tích hợp hiện tại và chạy lại các ca kiểm thử 2-hop, dùng [hướng dẫn chung](SLM_GRAPHRAG.md).

Bản thử nghiệm truy xuất 2-hop từ Neo4j dùng corpus `vnfootball_rag_v1_pilot` gồm **1 tài liệu, 6 đoạn và 2 phát biểu** đã đối chiếu đến từng trường Infobox. Neo4j thử nghiệm đọc baseline từ bản sao riêng ở `bolt://127.0.0.1:7688`. Các ứng viên của giai đoạn 3 tiếp tục chờ duyệt.

Vector E5 768 chiều và full-text xếp hạng các đoạn. Cypher lấy đường đi **CLB ← PLAYED_FOR — cầu thủ — PLAYED_FOR → CLB**, kiểm tra ID cạnh, hướng, nguồn, thời gian và liên kết đến các trường Infobox. Qwen nhận đường đi cùng văn bản nguồn để sắp xếp ID phát biểu. API kiểm tra các ID rồi dựng câu trả lời tiếng Việt kèm số dẫn chứng. Nếu Qwen gặp lỗi, API dựng câu từ dữ kiện đã kiểm tra và ghi cảnh báo. Nếu Neo4j hoặc index không sẵn sàng, API trả `503`. [Vector index](https://neo4j.com/docs/cypher-manual/current/indexes/search-indexes/vector-indexes/) · [Full-text index](https://neo4j.com/docs/cypher-manual/current/indexes/search-indexes/full-text-indexes/)

## Thử trên giao diện

Mở [chatbot tích hợp](http://127.0.0.1:8000/) và bấm **Thử câu hỏi 2-hop có dẫn chứng**. Chế độ **Tự động** cho phép tiếp tục hỏi về cầu thủ, HLV và CLB sau câu mẫu. Với câu hỏi về hai CLB, chế độ này ưu tiên kết quả đã đối chiếu từng trường Infobox, rồi tìm trong các bản ghi Neo4j có nguồn Wikipedia của cả hai cạnh nếu corpus chưa có kết quả. Khi kiểm thử riêng dẫn chứng, chọn **Chỉ dẫn chứng (1–3 hop)** và dùng các câu sau.

| Câu hỏi | Kết quả mong đợi |
|---|---|
| Cầu thủ nào từng thi đấu cho cả CLB Huế và Thể Công – Viettel? | Vũ Văn Quyết, đường đi hai cạnh và ký hiệu dẫn chứng `[1, 2]`. |
| Ai từng chơi cho Viettel và Huế? | Cùng cầu thủ, thứ tự hai CLB trong đường đi đảo lại. |
| Ai từng chơi cho Huế và Viettel năm 2023? | Chưa đủ bằng chứng cho năm được hỏi. Khoảng ở Huế là 2020–2022. |
| Ai từng chơi cho Huế và CLB Không Có? | Chatbot hỏi lại tên CLB. |

Mở hai thẻ dẫn chứng. Thẻ Huế phải chứa `years1`, `clubs1`. Thẻ Viettel phải chứa `years2`, `clubs2`. Cả hai cùng dẫn tới phiên bản `oldid=75624361`.

## Kiểm thử tự động

Chạy từ `C:\Mạng XH`. Hai chỉ mục phải báo `ONLINE`, với **1.130 nút** và **13.380 cạnh** nền.

```powershell
Set-Location -LiteralPath 'C:\Mạng XH'
.\.venv\Scripts\python.exe -X utf8 -m slm_graphrag.retrieval check --corpus 'runtime/phase5/vnfootball_rag_v1_phase5'
.\.venv\Scripts\python.exe -X utf8 scripts\check_phase4.py --url 'http://127.0.0.1:8000' --corpus-id vnfootball_rag_v1_phase5
```

Lệnh kiểm thử HTTP xác minh hai endpoint, schema phản hồi, hướng duyệt, hai nguồn, bộ lọc năm và giới hạn hop.

## Khởi động lại

Script Neo4j dùng bản sao ở `runtime/phase4/neo4j-preview`. Dùng `import` khi cần nạp corpus. Các lượt nạp lại cùng manifest giữ nguyên ID và số bản ghi.

```powershell
.\scripts\start_phase4_neo4j.ps1
.\.venv\Scripts\python.exe -X utf8 -m slm_graphrag.retrieval import
```

Chạy endpoint Qwen cục bộ tại `http://127.0.0.1:11434/v1` với model `qwen2.5:7b`. E5 dùng tệp ONNX và tokenizer trong `runtime/phase1/e5`. Các lệnh thủ công dưới đây dùng corpus thí điểm của Giai đoạn 4. Với bản tích hợp, chạy `.\scripts\start_graphrag.ps1`.

Nếu Qwen chưa chạy, mở PowerShell riêng ở `C:\Mạng XH` và dùng các tệp của lượt thử giai đoạn 1.

```powershell
$qwen = 'runtime/phase1'
& "$qwen/llama-b13004/llama-server.exe" --model "$qwen/models/qwen2.5-7b-instruct-q2_k.gguf" --host 127.0.0.1 --port 11434 --alias 'qwen2.5:7b' --api-key ollama --device Vulkan1 --ctx-size 4096 --parallel 1 --no-ui
```

Quay lại PowerShell dành cho chatbot để chạy:

```powershell
$env:GRAPHRAG_BACKEND = 'neo4j'
$env:GRAPHRAG_NEO4J_URI = 'bolt://127.0.0.1:7688'
$env:NEO4J_URI = $env:GRAPHRAG_NEO4J_URI
$env:GRAPHRAG_CORPUS_DIR = (Resolve-Path 'runtime/phase2/vnfootball_rag_v1_pilot').Path
.\.venv\Scripts\python.exe -X utf8 -m uvicorn football_graph.chatbot.app:app --host 127.0.0.1 --port 8000
```

Để chạy riêng các kiểm thử trên corpus thí điểm Giai đoạn 4, truyền `--corpus-id vnfootball_rag_v1_pilot`.

## Kết quả đã xác minh

Hai đoạn Infobox đúng đứng trong top 2 của truy xuất vector và đều nằm trong kết quả full-text. Lượt nạp lại giữ nguyên số bản ghi. Thử bỏ liên kết bằng chứng hoặc đổi phát biểu sang trạng thái chờ duyệt trong giao dịch rồi rollback đều loại đường đi. API trả `503` khi ngắt Neo4j, và hoạt động trở lại sau khi khởi động bằng script. [Báo cáo kiểm thử pilot](../evaluation/phase4/pilot_report.json)

## Cần kiểm tra thêm trước khi mở rộng

1. Duyệt ứng viên giai đoạn 3 và thêm các cặp CLB có nguồn độc lập. Ưu tiên nhiều cầu thủ đúng cùng câu hỏi, CLB đổi tên và hai cạnh có nguồn ở hai tài liệu khác nhau.
2. Dùng tập câu hỏi giữ riêng để đo đúng cầu thủ, hướng cạnh, năm, khả năng truy xuất đủ hai nguồn và chất lượng câu hỏi làm rõ.
3. Khi nạp corpus lớn hơn, đo độ trễ, ảnh hưởng của top-k và trường hợp có nhiều đường đi. Mỗi mẫu 3-hop cần bằng chứng riêng cho cả ba cạnh.
