# Giai đoạn 3 SLM–GraphRAG

Để đối chiếu báo cáo trích xuất cùng các giai đoạn khác, dùng [hướng dẫn chung](SLM_GRAPHRAG.md).

Giai đoạn 3 chạy Qwen trên các đoạn đã định phiên bản ở giai đoạn 2. Đầu ra là tên thực thể, ID đối chiếu, quan hệ ứng viên, trích dẫn và hàng chờ duyệt. Mỗi bản ghi lưu tài liệu, revision Wikipedia, ID đoạn, phiên bản bộ xử lý và phiên bản prompt.

## Trích xuất và đối chiếu

- Prompt yêu cầu JSON và giới hạn ba kiểu thực thể cùng sáu quan hệ `PLAYED_FOR`, `LOANED_TO`, `YOUTH_TRAINED_AT`, `NATIONAL_TEAM_AFFILIATION`, `HEAD_COACH_OF` và `ASSISTANT_COACH_OF`. Bộ đọc kiểm tra schema trước khi dùng kết quả.
- Liên kết thực thể ưu tiên tiêu đề Wikipedia khớp URL chuẩn trong đồ thị. Tên và alias được so khớp chính xác theo loại thực thể. Tên trùng, khác cách gọi và ID đang chờ rà soát được lưu cùng các ứng viên để người duyệt kiểm tra.
- Trích dẫn phải khớp nguyên văn đầu vào. Infobox giữ riêng các trường gốc có vị trí trong wikitext. Bộ kiểm tra đối chiếu chủ thể, loại quan hệ, đơn vị đích và năm. Năm bỏ ngỏ dùng `null`. Một ứng viên trong đoạn văn luôn cần rà soát ngữ nghĩa.
- Mỗi quan hệ có `status=candidate` và `review_status=pending`. `issues` ghi lý do cần xem kỹ. `baseline_edge_ids` chỉ các cạnh có cùng ID hai đầu, loại và thời gian trong baseline. Hai CSV và Neo4j được đọc độc lập với hàng chờ.

## Tập phát triển

[Tập phát triển](../evaluation/phase3/dev_cases.json) có 18 đoạn Infobox, ba đoạn cho mỗi loại quan hệ, và hai đoạn văn thử âm tính về đối thủ và thử việc. Nhãn Infobox được đối chiếu giữa trường nguồn và cạnh có sẵn. Hai đoạn thử âm tính có tên thực thể và danh sách quan hệ rỗng. Đây là tập phát triển nhỏ lấy mẫu từ dữ liệu đã có. Việc đánh giá tổng quát trên tập kiểm thử độc lập thuộc giai đoạn sau.

Độ đúng nhận dạng tính theo cặp tên nguyên văn và kiểu. Số liên kết đúng được báo riêng theo số mention tìm thấy và số mention có ID tham chiếu. Quan hệ chỉ khớp khi hai ID, loại và cả hai mốc năm đều đúng. So sánh với luật dùng cùng các ca Infobox; luật đọc trường và wikilink, tương ứng cách tiếp cận của pipeline hiện có.

## Kết quả chạy thử

| Chỉ số trên cùng tập phát triển | Prompt đầu | Prompt chỉnh và JSON Schema |
|---|---:|---:|
| Phản hồi khớp schema | 15/20 | 20/20 |
| Nhận dạng đúng tên và kiểu, trong 39 mention tham chiếu | 28 | 39 |
| Liên kết đúng ID, trong 39 mention tham chiếu | 26 | 37 |
| Quan hệ khớp cả hai ID, loại và thời gian, trong 18 tham chiếu | 10 | 14 |
| Quan hệ khớp tham chiếu sau kiểm tra nguồn tự động | 5 | 13 |

Luật Infobox khớp 18/18 quan hệ trên tập đã chọn. Qwen vẫn sinh quan hệ sai ở cả hai câu thử âm tính. Bộ kiểm tra đánh dấu cả hai ứng viên cần rà soát. Với Infobox, các lỗi còn lại gồm trích sai trường, mốc năm và nhầm HLV trưởng với trợ lý. Lượt `dev-v2` có 20 ứng viên, 13 qua các kiểm tra tự động và 7 được gắn lý do cần xem kỹ. Cả 20 vẫn ở trạng thái chờ duyệt. [Báo cáo lượt chạy và checksum](../evaluation/phase3/dev_run_summary.json)

## Chạy từ dự án gốc

Chạy lệnh từ `C:\Mạng XH`. Cần corpus giai đoạn 2 và endpoint Qwen tương thích OpenAI trên loopback. Lượt thử dùng Qwen2.5-7B-Instruct Q2_K với bí danh `qwen2.5:7b`. Weights có checksum trong báo cáo. [Cấu hình thử mô hình](SLM_GRAPHRAG_PHASE1.md)

```powershell
Set-Location -LiteralPath 'C:\Mạng XH'
$env:WITH_EXTENSION = '0'
.\.venv\Scripts\python.exe -X utf8 -m pip install -r requirements-graphrag.txt
.\.venv\Scripts\python.exe -X utf8 -m slm_graphrag.extraction --output 'runtime\phase3\dev-recheck'
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p 'test_phase3_extraction.py' -v
```

Chọn thư mục mới cho mỗi lượt chạy. Tệp `--cases` là mảng JSON có `id` và `chunk_id` cho mỗi mẫu. Trường `excerpt` có thể chọn một đoạn con nguyên văn, và `gold` dùng khi cần tính số đo. Dùng `--corpus` để chọn bản corpus và `--weights` để ghi checksum tệp GGUF. Endpoint mặc định là `http://127.0.0.1:11434/v1`. Có thể đặt khóa của endpoint bằng biến `EXTRACTION_API_KEY`. Lượt thử dùng [JSON Schema của llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).

| Tệp đầu ra | Nội dung |
|---|---|
| `model_outputs.jsonl` | Phản hồi mô hình, lỗi schema, thời gian và đối chiếu luật theo từng mẫu |
| `entities.jsonl` | Tên, loại, vị trí, ID chuẩn, cách liên kết và danh sách ID có thể khớp |
| `relation_candidates.jsonl` | Hàng chờ quan hệ có nguồn, trạng thái, lý do cần duyệt và cạnh trùng baseline |
| `run.json` | Checksum dữ liệu, prompt, cấu hình sinh và số đo trên tập phát triển |
| `prompt.txt` và `response_schema.json` | Hai tệp cấu hình trích xuất dùng cho lượt chạy |
