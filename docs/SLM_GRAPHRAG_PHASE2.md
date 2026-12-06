# Giai đoạn 2 SLM–GraphRAG

Để chạy lại kiểm tra corpus cùng các giai đoạn khác, dùng [hướng dẫn chung](SLM_GRAPHRAG.md).

## Corpus có phiên bản

`vnfootball_rag_v1` lấy đúng các phiên bản Wikipedia mà 2.319 cạnh `infobox_source_supported` trong hai CSV chuẩn hóa tham chiếu. Khóa tra nguồn gồm ngôn ngữ và revision ID. Bộ dựng kiểm tra checksum baseline, kiểm tra metadata bản chụp và dừng nếu thiếu phiên bản. Corpus thử nghiệm `vnfootball_rag_v1_pilot` dùng riêng trang Vũ Văn Quyết có `oldid=75624361`.

Bản dựng đầy đủ có **555 tài liệu Wikipedia tiếng Việt** và **5.698 đoạn**, gồm 3.874 đoạn Infobox và 1.824 đoạn văn. Mọi tài liệu đều có đoạn Infobox và đoạn văn. Đầu vào dài nhất là 320 token theo tokenizer E5. [Manifest bản dựng](../evaluation/phase2/corpus_manifest.json)

| Tệp trong corpus | Nội dung |
|---|---|
| `manifest.json` | Cấu hình chia đoạn, phiên bản tokenizer, số bản ghi và checksum các bảng |
| `documents.jsonl` | ID tài liệu, page ID, revision, URL, ngày lấy bản chụp, giấy phép, checksum và đường dẫn hai lớp văn bản |
| `raw/*.wikitext` và `normalized/*.txt` | Wikitext nguyên gốc và văn bản đã làm sạch dùng để chia đoạn |
| `chunks.jsonl` | ID đoạn, thứ tự trong tài liệu, loại đoạn, mục, văn bản, vị trí trong bản chuẩn hóa và dữ liệu nguồn |
| `edge_source_documents.jsonl` | 2.319 ánh xạ cạnh baseline đến đúng tài liệu. Trạng thái `revision_matched` ghi nhận khớp phiên bản. |
| `pilot_evidence.jsonl` | Hai ánh xạ cạnh đến đúng đoạn Infobox của mẫu 2-hop. Trạng thái `pilot_infobox_fields_matched` ghi nhận khớp các trường đã đối chiếu. |

Đoạn văn giữ phần mở đầu và các mục sự nghiệp, đội tuyển, huấn luyện được nhận diện từ hệ thống tiêu đề. Bộ xử lý bỏ bảng, chú thích, hình và các mục ngoài phạm vi như thống kê và danh hiệu. Đoạn Infobox giữ cặp trường năm và đội, wikilink, từng trích đoạn nguyên gốc và vị trí riêng của chúng. Có thể dùng `raw_quote` của mỗi trường để hiển thị trích dẫn.

Mỗi đoạn lưu `normalized_span` theo Unicode code point, đầu đoạn tính vào và cuối đoạn tính ra. Đoạn văn còn có `raw_section_span` bao quanh mục tương ứng trong wikitext. Trường Infobox có `fields[].raw_span` chỉ chính xác vị trí của từng trường. Các offset tính từ đầu tệp tương ứng.

Embedding nhận chính xác `embedding_prefix + text`. Tiền tố bắt đầu với `passage:` và chứa tiêu đề tài liệu và mục. Tổng ngân sách là **320 token** sau khi tính tiền tố và token đặc biệt. Các phần của một đoạn văn dài chồng lấn khoảng **50 token nội dung**, tùy vị trí ngắt từ. ID đoạn gồm ID tài liệu, phiên bản chia đoạn và thứ tự trong tài liệu. Mỗi tài liệu có URL phiên bản, URL lịch sử sửa đổi và thông tin giấy phép văn bản Wikipedia. [Điều khoản sử dụng Wikimedia](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use)

## Mẫu bằng chứng 2-hop

Hai cạnh `E003545` và `E003546` dùng vị trí riêng cho từng trường trong cùng bản chụp. Corpus đầy đủ và corpus thử nghiệm dùng cùng ID đoạn cho bản chụp này.

| Cạnh | Trường Infobox | Giá trị đã đối chiếu |
|---|---|---|
| `E003545` | `years1`, `clubs1` | Huế, 2020–2022 |
| `E003546` | `years2`, `clubs2` | Thể Công – Viettel, 2023–2026 |

Trạng thái đối chiếu tới đoạn cụ thể chỉ áp dụng cho hai cạnh mẫu. Việc trích xuất và kiểm tra quan hệ từ các đoạn còn lại thuộc giai đoạn 3. [Phiên bản Wikipedia dùng cho mẫu](https://vi.wikipedia.org/w/index.php?oldid=75624361)

## Dựng và kiểm tra lại

Chạy từ thư mục dự án `C:\Mạng XH`. Kiểm tra bản corpus có sẵn bằng [tokenizer E5 đã ghim ở giai đoạn 1](SLM_GRAPHRAG_PHASE1.md).

```powershell
$env:WITH_EXTENSION = '0'
.\.venv\Scripts\python.exe -X utf8 -m pip install -r requirements-graphrag.txt
$tokenizer = 'runtime\phase1\e5\tokenizer.json'
.\.venv\Scripts\python.exe -X utf8 -m slm_graphrag.corpus verify --tokenizer $tokenizer --output 'runtime\phase2\vnfootball_rag_v1'
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

Để dựng lại từ bản chụp trong `football_graph/pipeline_data/pages`, chọn đường dẫn đích mới. Lệnh kiểm tra toàn bộ đầu ra trước khi công bố corpus. Corpus nằm trong `runtime/`, ngoài Git.

```powershell
$pages = 'football_graph\pipeline_data\pages'
.\.venv\Scripts\python.exe -X utf8 -m slm_graphrag.corpus build --pages $pages --tokenizer $tokenizer --output 'runtime\phase2\vnfootball_rag_v1_pilot_rebuild' --pilot
.\.venv\Scripts\python.exe -X utf8 -m slm_graphrag.corpus build --pages $pages --tokenizer $tokenizer --output 'runtime\phase2\vnfootball_rag_v1_rebuild'
```
