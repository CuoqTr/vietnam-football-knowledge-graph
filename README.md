# Đồ thị tri thức bóng đá Việt Nam

Dự án cuối kỳ về mạng lưới cầu thủ, huấn luyện viên, câu lạc bộ và đội tuyển. Nguồn hiện có là Wikipedia tiếng Việt/Anh. Kho này bàn giao dữ liệu, pipeline trích xuất, phân tích mạng và báo cáo để phát triển tiếp chatbot GraphRAG có truy vấn Multi-hop.

## Bắt đầu tại đây

1. Đọc [hướng dẫn bàn giao](docs/HANDOFF.md) để biết phần đã có và việc cần làm tiếp.
2. Xem [tiến độ theo rubric](Progress.md) để biết hạng mục đã làm và phần còn thiếu.
3. Dùng [dữ liệu đã làm sạch](football_graph/cleaned_2026_11_09/) làm dữ liệu chính: **1.130 nút, 13.380 cạnh, 15 loại quan hệ**. Đây là bộ đã nhập Neo4j và được sử dụng trong các phần báo cáo chuẩn hóa/Neo4j.
4. Đọc [danh mục dữ liệu](docs/DATASETS.md) trước khi sử dụng kết quả phân tích của một phiên bản khác.
5. Xem [hướng dẫn đưa lên GitHub](docs/GITHUB.md) để tạo bản chia sẻ đã lọc.

Số lượng không chứng minh độ chính xác: bộ chính có 2.319 cạnh mang trạng thái `infobox_source_supported`, không phải toàn bộ cạnh đã được xác minh. Đã có chatbot hỏi đáp văn bản dùng các truy vấn Neo4j cố định; chưa có chatbot GraphRAG/vector search hoặc đánh giá chất lượng trả lời. Hai thư mục `assignment_network/` và `assignment_network_v2/` là các lượt dựng khác, chỉ giữ trên máy gốc và không đưa vào bản GitHub.

## Cấu trúc

```text
README.md                    Điểm bắt đầu
requirements.txt             Thư viện cho thu thập/trích xuất
requirements-analysis.txt    Thư viện phân tích mạng và Neo4j
docs/                        Hướng dẫn bàn giao, dữ liệu, GitHub
scripts/export_github.py     Xuất bản chia sẻ có kiểm tra checksum
archive/legacy_wiki/         Hai CSV điện ảnh cũ, không thuộc dữ liệu bóng đá
football_graph/
  *.py                       Pipeline, công cụ dựng đồ thị và kiểm thử
  PIPELINE.md                Chi tiết trích xuất Infobox/NLP theo luật
  cleaned_2026_11_09/        Dữ liệu chính: đã làm sạch và nhập Neo4j
  clean_neo4j/               Script nhập/kiểm tra Neo4j và kết quả phân tích bộ chính
  chatbot/                   Chat UI văn bản hỏi đáp trên Neo4j
  pipeline_data/output/      Kết quả của pipeline cơ sở
  network_analysis/          Phân tích cũ trên hai CSV bóng đá gốc
  bao_cao_typst/             Báo cáo, hình và PDF
  ...                        Các phiên bản cũ, xem docs/DATASETS.md
```

Giữ cấu trúc bên trong `football_graph/` vì script và tài liệu đang tham chiếu trực tiếp tới các đường dẫn này.

## Cài đặt và kiểm tra nhanh

Chạy từ thư mục gốc bằng Python 3.11 trở lên. Máy bàn giao dùng Python 3.14; các phiên bản Python khác cần kiểm tra lại khi cài thư viện.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s football_graph -p "test_extraction.py" -v
```

Cài thêm khi làm phần phân tích/Neo4j:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-analysis.txt
```

Có thể bắt đầu bằng CSV/GraphML đã xuất mà không cần chạy lại crawler hoặc cài Neo4j. Bản chia sẻ không kèm thư viện cài sẵn, bộ cài Java/Neo4j, database đang chạy hay cache Wikipedia. Xem [mô tả chatbot tiếng Việt](docs/CHATBOT.md) và [hướng dẫn chạy chi tiết](football_graph/chatbot/README.md).

## Nguồn và tái lập

- `cleaned_2026_11_09/vn_football_edges_clean.csv` giữ trạng thái bằng chứng và URL nguồn trong `evidence_status`, `evidence_url`. Không suy toàn bộ cạnh có nguồn chỉ vì đã nhập Neo4j. Giữ thông tin nguồn và tuân thủ giấy phép của từng trang khi phân phối lại nội dung; xem [quyền sử dụng nội dung Wikipedia](https://en.wikipedia.org/wiki/Wikipedia:Copyrights).
- `pipeline_data/pages/` là bản chụp nguồn cục bộ, không đưa vào Git. Cần bàn giao riêng nếu muốn đối chiếu đúng phiên bản nguồn hoặc chạy toàn bộ kiểm thử.
- Không chạy pipeline offline khi chưa khôi phục nguồn: các lệnh dựng lại có thể ghi đè kết quả hiện có bằng dữ liệu thiếu.
- Các báo cáo/ảnh sẵn có là kết quả lịch sử, không chứng minh Neo4j đang chạy trên máy vừa clone.

## Việc tiếp theo

Đánh giá trích xuất và chatbot → chọn/đo SLM ≤9B → mở rộng truy xuất Multi-hop có đồ thị con → đánh giá với bộ câu hỏi cố định. Chi tiết nằm trong [docs/HANDOFF.md](docs/HANDOFF.md).
