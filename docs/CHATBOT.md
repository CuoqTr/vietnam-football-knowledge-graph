# Chatbot hỏi đáp đồ thị bóng đá

Dùng [hướng dẫn chạy và duyệt SLM–GraphRAG](SLM_GRAPHRAG.md) để khởi động bản tích hợp trên cổng 8000, kiểm tra mô hình và chạy các ca nghiệm thu qua sáu giai đoạn.

## Duyệt tổng quan mạng

Trang chủ `/` tải nút và cạnh từ Neo4j. Tìm tên hoặc ID, lọc theo loại nút, loại quan hệ hay trạng thái dẫn chứng, rồi kéo hoặc thu phóng đồ thị. Chọn một nút để xem chân dung, chọn một đường nối để xem các cạnh gốc giữa hai nút. Nút **Mở chatbot** dẫn đến `/chat`.

## Các chế độ hỏi đáp

- **Tự động** truy vấn dataset Neo4j `vn_football_clean_20261109` gồm 1.130 nút, 13.380 quan hệ. Hỗ trợ hồ sơ cầu thủ, HLV, CLB, đội tuyển, lịch sử thi đấu, CLB chung và đường nối hai thực thể tối đa bốn cạnh. Nếu tên mơ hồ, chatbot có thể đưa ra các nút để người dùng chọn.
- **Chỉ dẫn chứng (1–3 hop)** dùng `vnfootball_rag_v1_full`, gồm toàn bộ 555 tài liệu và 5.698 đoạn từ Phase 2. Hiện có 13 quan hệ đã đối chiếu tới trường Infobox. Hỗ trợ các mẫu câu về mốc thời gian ở CLB, hai CLB một cầu thủ từng thi đấu và đường đi từ CLB qua cấp đội tuyển. Mỗi cạnh trên đường đi có nguồn và revision tương ứng.
- Với câu hỏi thời gian và hai CLB, **Tự động** ưu tiên trích đoạn đã đối chiếu rồi có thể tra tiếp hồ sơ Neo4j. Các bản ghi nền có liên kết nguồn hoặc trạng thái rà soát tùy trường hợp. Giao diện hiển thị mốc đã biết và báo những mốc còn trống.

Có thể thử câu hỏi ngay từ các nút mẫu trên giao diện. Mỗi ca được mô tả cùng kết quả mong đợi trong [bảng câu hỏi duyệt](SLM_GRAPHRAG.md#so-sánh-chế-độ-trên-chatbot).

### Đọc đồ thị con dưới câu trả lời

Chọn **Thử câu hỏi 3-hop**, rồi gửi câu hỏi. Đồ thị con hiển thị bốn nút theo thứ tự của đường đi. Mũi tên chỉ chiều của quan hệ trong dữ liệu. Khi có nhiều đường, dùng **Chọn đường đi** để chuyển giữa các kết quả.

Chọn một nút để xem điểm và hạng PageRank, mã cộng đồng Louvain và k-core. Các chỉ số tra theo ID trong [bảng chỉ số của toàn bộ 1.130 nút](../football_graph/clean_neo4j/node_metrics.csv). Chọn một cạnh để xem khoảng thời gian, trích đoạn hoặc liên kết nguồn mà câu trả lời cung cấp cho cạnh đó.

## Luồng xử lý

1. Trình duyệt gửi câu hỏi và lịch sử gần nhất cho luồng Tự động. Các mẫu câu 1–3 hop đã hỗ trợ được nhận diện theo cấu trúc câu hỏi.
2. Với câu hỏi chung, Qwen phân loại ý định và nhận diện thực thể. Backend kiểm tra kế hoạch và chọn truy vấn Cypher có sẵn, chỉ đọc.
3. Với câu hỏi có dẫn chứng, E5, full-text và truy vấn đồ thị hỗ trợ lấy đường đi. Backend kiểm tra quan hệ, nguồn và mốc thời gian theo chính sách của mẫu truy vấn.
4. Giao diện hiển thị câu trả lời, năm, hướng cạnh và liên kết nguồn. Nếu thiếu tài liệu hoặc tên chưa rõ, API nêu phạm vi hoặc yêu cầu làm rõ.

| API | Công dụng |
|---|---|
| `GET /` | Mở trang tổng quan mạng. |
| `GET /chat` | Mở giao diện chatbot. |
| `GET /api/health` | Kiểm tra Neo4j và số lượng nút, cạnh của dataset. |
| `GET /api/network/overview` | Lấy nút, cạnh và tọa độ để hiển thị toàn mạng. |
| `GET /api/network/nodes/{node_id}` | Tra các chỉ số mạng của nút trong snapshot. |
| `POST /api/chat` | Hỏi đáp Tự động, trả dữ kiện và lựa chọn định danh khi có. |
| `POST /api/v1/ask` | Hỏi đáp 1–3 hop có dẫn chứng theo [hợp đồng v1.0](../contracts/README.md). |

## Kiểm thử và phạm vi dữ liệu

Chạy `.\scripts\check_graphrag.ps1` khi chatbot đang chạy. Bộ duyệt xác minh checksum, kiểm tra corpus và index, chạy hồi quy HTTP và kiểm thử Python. [Kết quả đánh giá Giai đoạn 6](SLM_GRAPHRAG_PHASE6.md)

Kết quả phản ánh snapshot và phạm vi nguồn đã chọn. Khi lọc năm, hồ sơ cần có cả năm bắt đầu và năm kết thúc bao gồm năm được hỏi. Hồ sơ chỉ ghi một đầu mốc vẫn được trình bày trong câu hỏi lịch sử chung.
