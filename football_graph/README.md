# Sửa dữ liệu mạng bóng đá Việt Nam

> **Dữ liệu chính đã nhập Neo4j và dùng trong báo cáo:** `cleaned_2026_11_09/vn_football_nodes_clean.csv` và `vn_football_edges_clean.csv`, gồm **1.130 nút, 13.380 cạnh**. Script nhập và kết quả nằm trong `clean_neo4j/`. Đọc [README gốc](../README.md), [hướng dẫn làm tiếp](../docs/HANDOFF.md) và [danh mục dữ liệu](../docs/DATASETS.md). Nội dung bên dưới là lịch sử các lượt dựng khác; `assignment_network_v2/` không phải bộ dữ liệu của báo cáo Neo4j này.

**Bản mới theo yêu cầu 1.000 nút / 5.000 cạnh:** xem [assignment_network_v2/README.md](assignment_network_v2/README.md). Phạm vi toàn bộ sự nghiệp, các hạng đấu và cấp tuyển Việt Nam, gồm bóng đá nữ và ngoại binh/HLV tại CLB trong nước. Chạy `python football_graph/rebuild_expanded_network.py --women --foreign` tại thư mục dự án. Các bản `assignment_network/`, `topic_network/` và `release/` bên dưới được giữ để đối chiếu, không cộng số liệu giữa các bản.

**Bản theo đề tài cầu thủ–HLV:** xem [topic_network/README.md](topic_network/README.md). Có mạng người riêng, sơ đồ PNG, GraphML, sự kiện chuyển CLB và ngữ cảnh đội tuyển/nhiệm kỳ. Đây là điểm bắt đầu cho yêu cầu hiện tại; không dùng số nút của bản mở rộng `release/` làm số cầu thủ/HLV Việt Nam.

**Cập nhật 07/11/2026:** pipeline tự động từ Wikipedia đến Infobox và NLP nằm trong [PIPELINE.md](PIPELINE.md). Kết quả mới ở `pipeline_data/output/`. Nội dung bên dưới mô tả riêng bộ sửa TXT thủ công ban đầu, không phải số liệu pipeline mới.

Đây là bản sửa có kiểm soát từ knowledge_graph.txt, không phải bộ dữ liệu hoàn chỉnh đạt yêu cầu môn học. Chỉ dùng nội dung Wikipedia tiếng Anh/Việt. Không dùng báo ngoài Wikipedia hoặc dữ liệu Wikidata. Không sửa dự án film_graph có sẵn.

## Đọc kết quả

- `output/knowledge_graph_fixed.txt`: bản dễ đọc, chỉ gồm quan hệ đã đối chiếu với nội dung Wikipedia.
- `output/nodes.csv`, `output/edges.csv`: graph đã đối chiếu nguồn; mã người độc lập vai trò, có loại đội tuyển riêng, cạnh có thời gian và nguồn.
- `output/nodes_review.csv`: khai báo nút cũ đã bỏ dòng lặp, 16 chuỗi nghi bị cắt/hỏng được cách ly; tên chưa định danh vẫn giữ để kiểm tra.
- `output/edges_review.csv`: toàn bộ 102 bộ ba cũ không trùng, kèm số dòng gốc và quyết định kiểm tra. Không nhập thẳng bảng này vào graph chính.
- `output/stats.json`: thống kê tính lại từ dữ liệu, không dùng số ghi ở đầu tệp gốc.
- `input_original.txt`: bản sao nguyên gốc để truy vết; tệp Downloads không bị thay đổi.
- `reviewed_facts.json`: 22 quan hệ được đối chiếu thủ công từ 3 trang Wikipedia, là dữ liệu đầu vào có thể sửa và bổ sung.
- `relation_schema.json`: định nghĩa 12 quan hệ đề xuất, không có nghĩa tập dữ liệu hiện có đủ 12 loại.

## Các sửa đổi thực tế

1. Tách 27 dòng khai báo nút lặp và 7 dòng cạnh lặp khỏi các bảng rà soát. Các số dòng gốc vẫn được giữ.
2. Cách ly 16 tên dạng mảnh văn bản, không dùng bộ lọc tên viết hoa làm bằng chứng người.
3. Phát hiện 20 tên đầu cạnh thiếu khai báo; tạo bản ghi chờ định danh, không tự biến thành CLB/người đã xác minh.
4. Đổi quan hệ Lê Quốc Vượng đến HAGL năm 2003 thành cho mượn dựa trên mục Club career.
5. Loại hai cạnh Công Phượng thi đấu cho Hà Nội/Becamex Bình Dương khỏi graph đã đối chiếu: nguồn nói về đối thủ trong mục Hồ Chí Minh City, không xác nhận là CLB sự nghiệp.
6. Bổ sung lịch sử đào tạo trẻ, cho mượn, thi đấu đội tuyển, làm trợ lý và làm HLV trưởng có nguồn.
7. Không tự chuyển COACH_TRAINED sang một nhãn duy nhất, vì nhãn gốc trộn nhiều nghĩa.
8. Không gộp tên người trùng hoặc CLB đổi tên nếu chưa xác minh; không đếm số tên thành số thực thể thực tế.

## Chạy lại

Từ thư mục C:\Mạng XH:

```powershell
python football_graph/repair_graph.py
```

Python chuẩn, không cần cài thư viện. Kết quả được tạo lại trong output. Script kiểm tra ID cạnh trùng, đầu cạnh tồn tại, đúng kiểu nút theo schema và URL nguồn chỉ thuộc Wikipedia Việt/Anh. Đây là kiểm tra toàn vẹn, không phải đánh giá độ chính xác NLP.

## Quy ước bằng chứng và thời gian

`evidence_summary` là diễn giải ngắn, không phải câu nguyên văn. `source_section` định vị mục và `wikipedia_url` dẫn nguồn. Hai trang có mã phiên bản cố định; trang Công Phượng còn thiếu revision_id và phải bổ sung khi thu thập lại. Chưa có bản chụp HTML/wikitext nguồn.

Thời gian trống nghĩa là chưa biết, không có nghĩa còn đang thi đấu/làm việc. PLAYED_FOR biểu diễn giai đoạn sự nghiệp ở đội một theo nguồn, không khẳng định thi đấu liên tục mỗi mùa. LOANED_TO được lưu riêng; chưa nhân đôi thành PLAYED_FOR để tăng số cạnh. Trường hợp Hòa Bình ở trang Quốc Vượng có mốc Infobox/nội dung không thống nhất: để trống kết thúc và ghi chú.

Mã nội bộ trong tập đã đối chiếu là ID biên tập cho tập nhỏ; trước khi mở rộng cần ánh xạ Wikipedia page_id/URL và liên kết liên ngôn ngữ, kiểm tra redirect và người trùng tên. Không tự động hợp nhất CLB lịch sử bằng tên.

## Hoàn thiện pipeline NLP

Chưa có code tạo graph bóng đá gốc trong workspace; repair_graph.py chỉ sửa bản xuất và tái tạo tập đã đối chiếu, KHÔNG phải bộ thu thập/NLP hoàn chỉnh.

Người 1 cần cung cấp hoặc xây bộ thu thập Wikipedia lưu page_id, revision_id, URL, wikitext/HTML và các mục liên quan. Tách Youth career, Senior career, International career, Managerial career; không quét toàn trang rồi nối mọi tên CLB với chủ thể. Với văn bản, nhận diện chủ thể từng câu, phủ định, thử việc, tin đồn và đối thủ trước khi tạo cạnh.

Người 2 chuẩn hóa thực thể, kiểm tra schema và nhập graph đã duyệt vào CSDL. Không suy ra phát hiện/đào tạo/triệu tập từ trùng nhiệm kỳ. Chuyển nhượng cần sự kiện và thời gian; nếu có CLB nguồn thì thêm thuộc tính `from_club_id`, không tự ghép các dòng FROM/TO không rõ sự kiện.

Cả hai xây tập kiểm thử độc lập theo từng loại quan hệ, gán nhãn chéo một phần, giải quyết bất đồng và báo cáo precision/recall/F1. Tập đã được sửa bằng tay này có thể làm dữ liệu phát triển; không dùng để tuyên bố độ chính xác của một bộ trích xuất tự động.

## Phần chưa đạt

Hiện có 19 nút, 22 cạnh đã đối chiếu, 6 loại quan hệ thực có. Chưa đạt chỉ tiêu nút/cạnh/10 loại quan hệ, chưa chứng minh >90%, chưa nhập Neo4j. Các quan hệ phát hiện, trực tiếp đào tạo, đôn lên đội một và triệu tập HLV–cầu thủ chưa có bằng chứng trong tập đã đối chiếu. Không thêm quan hệ giả để đủ chỉ tiêu.
