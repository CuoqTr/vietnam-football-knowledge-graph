# Bàn giao phần cuối kỳ

Quy trình mở chatbot và duyệt các giai đoạn nằm trong [hướng dẫn SLM–GraphRAG tổng hợp](SLM_GRAPHRAG.md).

## Dữ liệu bắt đầu

Dùng **`football_graph/cleaned_2026_11_09/`** làm bộ dữ liệu chính để tiếp tục đúng phần đã làm sạch, nhập Neo4j và viết báo cáo: **1.130 nút, 13.380 cạnh, 15 loại quan hệ**. `assignment_network/` và `assignment_network_v2/` là các lượt dựng khác, chỉ giữ trên máy gốc và không nằm trong bản GitHub.

| Tệp | Dùng để làm gì |
|---|---|
| `cleaned_2026_11_09/vn_football_nodes_clean.csv` | Node chuẩn hóa: `Id`, `Label`, loại thực thể, vai trò và nguồn |
| `cleaned_2026_11_09/vn_football_edges_clean.csv` | Cạnh chuẩn hóa: `Id`, `Source`, `Target`, `relation`, trạng thái và URL bằng chứng |
| `clean_neo4j/analyze_clean.py` | Đọc hai CSV, nhập/đối chiếu Neo4j và chạy phân tích trên dữ liệu đọc lại |
| `clean_neo4j/stats.json` | Số liệu của bộ chính và kết quả đối chiếu database lịch sử |
| `clean_neo4j/node_metrics.csv` | Điểm xếp hạng, cộng đồng và k-core |
| `clean_neo4j/vn_football_network.html` | Sơ đồ tương tác của bộ chính |
| `clean_neo4j/BAO_CAO.md` | Kết quả phân tích bộ chính |

Các đường dẫn trong bảng tính từ `football_graph/`. Script `clean_neo4j/analyze_clean.py` mặc định đọc `cleaned_2026_11_09/`; `network_analysis/` dùng hai CSV gốc khác. Không đổi tên tệp để tráo bộ dữ liệu.

Báo cáo tương ứng: `bao_cao_typst/chuong-5-neo4j.typ`, `chuong-6-7-neo4j.typ`, `chuong-8-ket-luan.typ`, cùng các mục giới thiệu, tiền xử lý và phân tích ghi 1.130 nút/13.380 cạnh. `chuong-5-7.typ` và PDF cùng tên thuộc bản cũ.

## Hiện đã có

- Thu thập Wikipedia Anh/Việt, lưu metadata và bản chụp nguồn cục bộ.
- Trích xuất Infobox bằng `mwparserfromhell`; nhận diện/link thực thể dựa trên wikilink và quan hệ bằng luật.
- Chuẩn hóa redirect/langlink, giữ bằng chứng, dựng các phiên bản đồ thị.
- Các bài kiểm thử cấu trúc, phạm vi và hành vi trích xuất.
- PageRank, Louvain, k-core, đường đi và sơ đồ trên bộ CSV gốc; có một lượt phân tích riêng trên dữ liệu đã làm sạch.
- Các phần báo cáo Typst và PDF.

Chatbot đã có chế độ Neo4j và chế độ thử nghiệm 2-hop với hai đoạn Infobox đã đối chiếu. Bộ corpus giai đoạn 2 gồm 555 tài liệu và 5.698 đoạn. Kết quả thử SLM và corpus được ghi trong tài liệu riêng. [Hướng dẫn chatbot](CHATBOT.md) · [Thử mô hình](SLM_GRAPHRAG_PHASE1.md) · [Corpus](SLM_GRAPHRAG_PHASE2.md)

## Thứ tự hoàn thành

### 1. Chốt dữ liệu và đánh giá trích xuất

- Đọc `docs/DATASETS.md` và thống nhất phiên bản.
- Lấy mẫu trên đúng hai CSV đã làm sạch. Không dùng mẫu `review_*.csv` của v2 để báo precision cho bộ chính.
- Gán nhãn độc lập; kiểm tra đúng thực thể, hướng quan hệ, thời gian và bằng chứng.
- Báo cáo precision trên mẫu có nhãn. Muốn tính recall/F1 cần corpus câu được gán nhãn đầy đủ; các mẫu cạnh hiện tại chưa đủ.
- Lưu riêng dữ liệu phát triển và kiểm thử; nếu sửa luật theo một mẫu thì tạo holdout mới để báo cáo cuối.

### 2. Chọn SLM ≤9 tỷ tham số

- Ghi model ID, số tham số, nguồn model card, bản lượng tử nếu có và cấu hình máy.
- Chạy thử trích xuất thực thể/quan hệ ra JSON trên dữ liệu phát triển, so sánh với baseline luật hiện tại.
- Đo chất lượng tiếng Việt, độ đúng JSON, thời gian và bộ nhớ; lưu prompt và kết quả để tái lập.
- Có thể dùng cùng SLM cho trích xuất và tạo đáp án. Không cần fine-tune nếu chưa có dữ liệu và lý do thực nghiệm.

### 3. Phân tích mạng trên cùng phiên bản dữ liệu

- Tiếp tục từ `clean_neo4j/analyze_clean.py`; xác định đồ thị có hướng/vô hướng, đa cạnh/đơn và loại cạnh dùng trong phép chiếu.
- Chạy PageRank; phát hiện cộng đồng và tìm lõi bằng k-core.
- Với thế giới nhỏ: báo cáo khoảng cách trung bình trên thành phần liên thông lớn nhất, độ bao phủ node, độ phân cụm và so sánh mạng ngẫu nhiên phù hợp.
- Kết luận dựa trên kết quả đo, không giả định dữ liệu chắc chắn là mạng thế giới nhỏ.

### 4. Truy xuất đồ thị và bằng chứng

- Nạp hai CSV sạch bằng `clean_neo4j/analyze_clean.py` vào Neo4j đã cài trên máy nhận, hoặc dùng CSV/NetworkX cho bản thử nghiệm.
- Liên kết câu hỏi với node, lấy đường đi theo loại quan hệ và kiểm tra `evidence_status`, `evidence_url` của từng cạnh.
- Hiện có 2.319/13.380 cạnh mang trạng thái `infobox_source_supported`. Corpus đã truy ngược được cả 2.319 cạnh đến đúng phiên bản Wikipedia. Hai cạnh thử nghiệm đã đối chiếu trực tiếp đến từng trường Infobox.
- Không nối `evidence.csv` của v2 vào bộ chính chỉ theo mã cạnh; hai phiên bản dùng schema và định danh khác nhau, cần đối chiếu thực thể–quan hệ–nguồn trước.
- Giữ nguồn đến từng cạnh; xử lý tên khác, trùng tên, quan hệ ngược hướng và ràng buộc thời gian.
- Giai đoạn 3 đã có batch Qwen để tạo hàng chờ thực thể và quan hệ. [Hướng dẫn trích xuất](SLM_GRAPHRAG_PHASE3.md)
- Nếu dùng Neo4j, đặt URI/tài khoản trong biến môi trường. Không đưa mật khẩu hoặc database đang chạy vào Git.

### 5. Chatbot Multi-hop và hiển thị đồ thị

- Mẫu 2-hop Huế–Vũ Văn Quyết–Thể Công Viettel đã chạy bằng corpus cục bộ. Các mẫu 3-hop cần thêm đối chiếu bằng chứng.
- Ví dụ: cầu thủ nào từng thuộc cả CLB A và CLB B? Đường đi CLB–cầu thủ–CLB đủ để thử bộ lọc chung.
- Ví dụ HLV–cầu thủ–CLB: chỉ dùng quan hệ HLV–cầu thủ có bằng chứng trực tiếp; không suy triệu tập/đào tạo chỉ từ cùng CLB hoặc nhiệm kỳ.
- Hiển thị đáp án, thực thể trung gian, loại quan hệ, nguồn và đồ thị con được sử dụng.
- Khi thiếu bằng chứng, trả lời chưa đủ dữ liệu.

### 6. Đánh giá ứng dụng và hoàn thiện báo cáo

- Chuẩn bị bộ câu hỏi cố định gồm 1-hop, 2-hop, 3-hop và câu không có đáp án.
- Lưu đáp án, đường đi và nguồn chuẩn; giữ riêng bộ phát triển và kiểm thử.
- So sánh SLM thuần, RAG văn bản và GraphRAG trên cùng bộ câu hỏi.
- Báo cáo độ đúng đáp án, đường đi, dẫn nguồn và độ trễ; thêm ví dụ thành công/thất bại.
- Đồng bộ số liệu, hình và nguồn dữ liệu trong báo cáo với phiên bản thực sự dùng.

## Các điểm cần biết khi chuyển máy

- Cài thư viện bằng `requirements.txt` và `requirements-analysis.txt`; không sao chép `vendor/`.
- `network_analysis/start_neo4j.ps1` còn đường dẫn riêng của máy cũ: cần cấu hình lại hoặc khởi động Neo4j đã cài trên máy mới.
- `network_analysis/verify_viewer.py` mặc định tìm Chrome ở đường dẫn Windows thông dụng.
- `render_topic_network.py` dùng font Arial trên Windows; cần chỉnh font nếu chạy trên hệ điều hành khác.
- Bản GitHub không có `pipeline_data/pages/` và hai snapshot assignment. CSV sạch vẫn dùng được; chạy lại pipeline cần bản chụp nguồn. Full tests lịch sử cần thêm hai snapshot assignment; xem `docs/GITHUB.md`.
- Tải lại Wikipedia trực tuyến có thể lấy phiên bản khác và không tái tạo đúng fingerprint hiện tại. Giữ snapshot mới ở lượt riêng, không ghi đè bản đã dùng để đánh giá.
