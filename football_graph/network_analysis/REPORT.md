# Phân tích mạng bóng đá Việt Nam

## Phạm vi và phương pháp
Chỉ phân tích `football_graph/vn_football_nodes.csv` và `football_graph/vn_football_edges.csv`. Không trộn các bản release/topic/assignment.
Giữ nguyên toàn bộ ID, chiều và loại quan hệ trong đồ thị đa cạnh gốc. Các cạnh khác ID vẫn được nhập kể cả trùng bộ ba.
PageRank dùng cặp nút có hướng duy nhất, không trọng số, alpha=0,85. Các chỉ số cấu trúc, betweenness chính xác, closeness, k-core và Louvain dùng cặp nút vô hướng duy nhất, bỏ tự nối, không trọng số. Louvain resolution=1, seed=42. Closeness có hiệu chỉnh thành phần rời rạc của NetworkX.
Bậc unique là số hàng xóm khác nhau; raw_in/out_degree là số quan hệ CSV. Không dùng số dòng lặp làm trọng số. Hướng theo CSV có thể không biểu diễn luồng ảnh hưởng; PageRank ở đây chỉ là chỉ số cấu trúc.

## Thống kê

| Chỉ số | Giá trị |
|---|---|
| nodes | 746 |
| raw_edges | 9603 |
| directed_unique_pairs | 8211 |
| undirected_unique_pairs | 8020 |
| duplicate_triples_extra_rows | 0 |
| self_loops | 0 |
| mean_unique_degree | 21.501340 |
| density_directed | 0.014774 |
| density_undirected | 0.028861 |
| weak_components | 36 |
| strong_components | 477 |
| average_clustering | 0.321420 |
| transitivity | 0.129694 |
| largest_component_diameter | 6 |
| largest_component_average_shortest_path | 2.434056 |
| louvain_communities | 42 |
| modularity | 0.287427 |
| max_kcore | 19 |

Thành phần lớn nhất có 711 nút; 35 nút cô lập. Louvain tìm được 7 cộng đồng có nhiều nút và 35 cộng đồng đơn lẻ.

## Loại nút

| Loại | Số lượng |
|---|---|
| Câu lạc bộ | 132 |
| Đội tuyển quốc gia | 13 |
| Huấn luyện viên | 7 |
| Cầu thủ | 501 |
| Cầu thủ & Huấn luyện viên | 93 |

## Loại quan hệ

| Loại | Số lượng |
|---|---|
| Đào tạo trẻ tại CLB | 367 |
| Thi đấu tại CLB | 1487 |
| Chuyển nhượng giữa các CLB | 814 |
| Triệu tập đội tuyển quốc gia | 1461 |
| Huấn luyện tại CLB | 177 |
| Huấn luyện đội tuyển quốc gia | 44 |
| Cho mượn giữa các CLB | 430 |
| Trợ lý huấn luyện tại CLB | 35 |
| Trợ lý huấn luyện đội tuyển quốc gia | 13 |
| Trọng dụng đội tuyển quốc gia | 956 |
| Trọng dụng tại CLB | 2 |
| Đôn lên đội 1 | 184 |
| Chịu sự chỉ đạo của HLV | 2604 |
| Đồng đội tại CLB | 1029 |

## Top 10 — PageRank

| ID | Tên | Loại | Điểm |
|---|---|---|---|
| CLB00120 | Thành phố Hồ Chí Minh | Câu lạc bộ | 0.036673 |
| CLB00098 | Xi măng Xuân Thành Sài Gòn | Câu lạc bộ | 0.033270 |
| CLB00038 | Hà Nội | Câu lạc bộ | 0.031121 |
| CLB00114 | Lam Sơn Thanh Hóa | Câu lạc bộ | 0.029261 |
| CLB00100 | SHB Đà Nẵng | Câu lạc bộ | 0.027951 |
| CLB00046 | Hải Phòng | Câu lạc bộ | 0.026263 |
| CLB00007 | Bình Dương | Câu lạc bộ | 0.025821 |
| CLB00020 | Công an Hà Nội | Câu lạc bộ | 0.025238 |
| CLB00033 | Thành phố Đồng Nai | Câu lạc bộ | 0.024594 |
| CLB00054 | Hồng Lĩnh Hà Tĩnh | Câu lạc bộ | 0.024355 |

## Top 10 — Độ trung gian

| ID | Tên | Loại | Điểm |
|---|---|---|---|
| DTQG00002 | Đội tuyển bóng đá quốc gia Việt Nam | Đội tuyển quốc gia | 0.104870 |
| DTQG00005 | Đội tuyển bóng đá U-23 quốc gia Việt Nam | Đội tuyển quốc gia | 0.067073 |
| CLB00055 | Huế | Câu lạc bộ | 0.038778 |
| CLB00122 | Thể Công – Viettel | Câu lạc bộ | 0.032917 |
| CLB00046 | Hải Phòng | Câu lạc bộ | 0.032154 |
| CLB00038 | Hà Nội | Câu lạc bộ | 0.032061 |
| CLB00120 | Thành phố Hồ Chí Minh | Câu lạc bộ | 0.029617 |
| CLB00052 | Hoàng Anh Gia Lai | Câu lạc bộ | 0.028841 |
| PHLV00016 | Hoàng Văn Phúc | Cầu thủ & Huấn luyện viên | 0.027347 |
| PHLV00013 | Hoàng Anh Tuấn | Cầu thủ & Huấn luyện viên | 0.024059 |

## Top 10 — Số hàng xóm

| ID | Tên | Loại | Điểm |
|---|---|---|---|
| DTQG00002 | Đội tuyển bóng đá quốc gia Việt Nam | Đội tuyển quốc gia | 275.000000 |
| DTQG00005 | Đội tuyển bóng đá U-23 quốc gia Việt Nam | Đội tuyển quốc gia | 252.000000 |
| PHLV00016 | Hoàng Văn Phúc | Cầu thủ & Huấn luyện viên | 174.000000 |
| PHLV00039 | Nguyễn Hữu Thắng | Cầu thủ & Huấn luyện viên | 158.000000 |
| PHLV00013 | Hoàng Anh Tuấn | Cầu thủ & Huấn luyện viên | 152.000000 |
| CLB00038 | Hà Nội | Câu lạc bộ | 148.000000 |
| PHLV00059 | Park Hang-seo | Cầu thủ & Huấn luyện viên | 147.000000 |
| PHLV00061 | Phan Thanh Hùng | Cầu thủ & Huấn luyện viên | 141.000000 |
| PHLV00076 | Trương Việt Hoàng | Cầu thủ & Huấn luyện viên | 141.000000 |
| CLB00120 | Thành phố Hồ Chí Minh | Câu lạc bộ | 138.000000 |

## Diễn giải và giới hạn
Nút có độ trung gian cao nằm trên nhiều đường đi ngắn nhất, phù hợp để khảo sát vai trò nối các nhóm. PageRank cao phản ánh cấu trúc liên kết có hướng của bộ CSV, không chứng minh tài năng, quyền lực hay chất lượng chuyên môn.
Cộng đồng là kết quả phân cụm cấu trúc, không tự động tương đương CLB, thời kỳ hoặc quan hệ xã hội thực tế. Mạng trộn người, CLB và đội tuyển nên cần so sánh trong từng loại nút khi diễn giải.
Hai CSV không có thời gian, bằng chứng cho từng cạnh hay điểm tin cậy; không thể xác nhận đồng thời thi đấu, quan hệ nhân quả hoặc độ chính xác trích xuất chỉ bằng thống kê. Dữ liệu có thể gộp nhiều giai đoạn sự nghiệp.

## Trực quan hóa
Mở `network.html` trực tiếp: tìm tên/ID, chọn loại nút hoặc quan hệ, bấm nút để xem thông tin và các hàng xóm; kéo nền và cuộn để di chuyển/phóng to. Nhãn cộng đồng, PageRank và các số đo lấy từ toàn mạng; lọc chỉ thay đổi phần hiển thị. Sơ đồ mặc định gộp các quan hệ giữa một cặp nút, bỏ mũi tên để dễ đọc; chọn nút để tra quan hệ có hướng và ID gốc.
Ảnh toàn mạng: `network.png`; biểu đồ top 12: `rankings.png`; mở bằng Gephi: `network.graphml`.

## Tài liệu phương pháp
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.centrality.betweenness_centrality.html
- https://neo4j.com/docs/getting-started/data-import/csv-import/
- https://neo4j.com/docs/graph-data-science/current/algorithms/louvain/
