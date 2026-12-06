# Đồ thị tri thức bóng đá Việt Nam

Dự án cuối kỳ về mạng lưới cầu thủ, huấn luyện viên, câu lạc bộ và đội tuyển. Nguồn hiện có là Wikipedia tiếng Việt/Anh. Kho này bàn giao dữ liệu, pipeline trích xuất, phân tích mạng và báo cáo để phát triển tiếp chatbot GraphRAG có truy vấn Multi-hop.

**Để chạy chatbot và duyệt cả sáu giai đoạn**, dùng [hướng dẫn SLM–GraphRAG tổng hợp](docs/SLM_GRAPHRAG.md).

## Bắt đầu tại đây

1. Đọc [hướng dẫn bàn giao](docs/HANDOFF.md) để biết phần đã có và việc cần làm tiếp.
2. Xem [tiến độ theo rubric](Progress.md) để biết hạng mục đã làm và phần còn thiếu.
3. Dùng [dữ liệu đã làm sạch](football_graph/cleaned_2026_11_09/) làm dữ liệu chính: **1.130 nút, 13.380 cạnh, 15 loại quan hệ**. Đây là bộ đã nhập Neo4j và được sử dụng trong các phần báo cáo chuẩn hóa/Neo4j.
4. Đọc [danh mục dữ liệu](docs/DATASETS.md) trước khi sử dụng kết quả phân tích của một phiên bản khác.
5. Xem [hướng dẫn đưa lên GitHub](docs/GITHUB.md) để tạo bản chia sẻ đã lọc.
6. Xem [hướng dẫn chatbot](docs/CHATBOT.md) để chạy từ thư mục dự án, hoặc xem [kết quả thử mô hình](docs/SLM_GRAPHRAG_PHASE1.md) và [corpus Wikipedia](docs/SLM_GRAPHRAG_PHASE2.md).
7. Xem [giai đoạn 3](docs/SLM_GRAPHRAG_PHASE3.md) để chạy trích xuất, liên kết thực thể và tạo hàng chờ duyệt quan hệ.
8. Xem [giai đoạn 4](docs/SLM_GRAPHRAG_PHASE4.md) để chạy và kiểm thử truy xuất 2-hop từ Neo4j.
9. Xem [giai đoạn 5](docs/SLM_GRAPHRAG_PHASE5.md) để thử câu hỏi thời gian và truy xuất có dẫn chứng 1–3 hop.
10. Xem [giai đoạn 6](docs/SLM_GRAPHRAG_PHASE6.md) để đọc kết quả đánh giá và chạy lại trên máy khác.

Bộ chính có 2.319 cạnh mang trạng thái `infobox_source_supported`. Chatbot có chế độ Tự động và chế độ Chỉ dẫn chứng 1–3 hop dùng các cạnh đã đối chiếu tới trường Infobox. Hai thư mục `assignment_network/` và `assignment_network_v2/` là các lượt dựng khác và được giữ trên máy gốc.

## Cấu trúc

```text
README.md                    Điểm bắt đầu
requirements.txt             Thư viện cho thu thập/trích xuất
requirements-analysis.txt    Thư viện phân tích mạng và Neo4j
requirements-graphrag.txt    Thư viện dựng corpus và kiểm thử GraphRAG
contracts/                   Hợp đồng và phản hồi mẫu API dẫn chứng
slm_graphrag/corpus/          Dựng và kiểm tra corpus theo phiên bản
docs/                        Hướng dẫn bàn giao, dữ liệu, GitHub
scripts/export_github.py     Xuất bản chia sẻ có kiểm tra checksum
archive/legacy_wiki/         Hai CSV điện ảnh cũ, không thuộc dữ liệu bóng đá
football_graph/
  *.py                       Pipeline, công cụ dựng đồ thị và kiểm thử
  PIPELINE.md                Chi tiết trích xuất Infobox/NLP theo luật
  cleaned_2026_11_09/        Dữ liệu chính: đã làm sạch và nhập Neo4j
  clean_neo4j/               Script nhập/kiểm tra Neo4j và kết quả phân tích bộ chính
  chatbot/                  Giao diện và API hỏi đáp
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
$env:WITH_EXTENSION = '0'
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s football_graph -p "test_extraction.py" -v
```

Cài thêm khi làm phần phân tích/Neo4j:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-analysis.txt
```

Có thể bắt đầu bằng CSV/GraphML đã xuất mà không cần chạy lại crawler hoặc cài Neo4j. Bản chia sẻ không kèm thư viện cài sẵn, bộ cài Java/Neo4j, database đang chạy hay cache Wikipedia.

## Nguồn và tái lập

- `cleaned_2026_11_09/vn_football_edges_clean.csv` giữ trạng thái bằng chứng và URL nguồn trong `evidence_status`, `evidence_url`. Không suy toàn bộ cạnh có nguồn chỉ vì đã nhập Neo4j. Giữ thông tin nguồn và tuân thủ giấy phép của từng trang khi phân phối lại nội dung; xem [quyền sử dụng nội dung Wikipedia](https://en.wikipedia.org/wiki/Wikipedia:Copyrights).
- `pipeline_data/pages/` là bản chụp nguồn cục bộ, không đưa vào Git. Cần bàn giao riêng nếu muốn đối chiếu đúng phiên bản nguồn hoặc chạy toàn bộ kiểm thử.
- Không chạy pipeline offline khi chưa khôi phục nguồn: các lệnh dựng lại có thể ghi đè kết quả hiện có bằng dữ liệu thiếu.
- Các báo cáo/ảnh sẵn có là kết quả lịch sử, không chứng minh Neo4j đang chạy trên máy vừa clone.

## Việc tiếp theo

Việc tiếp theo là mở rộng trích xuất và đối chiếu bằng chứng, sau đó đánh giá chatbot bằng bộ câu hỏi cố định. [Chi tiết bàn giao](docs/HANDOFF.md)
