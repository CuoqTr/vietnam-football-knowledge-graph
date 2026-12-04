# Phân tích mạng bóng đá Việt Nam

Nguồn là hai CSV đã làm sạch ngày 09/11/2026. Mỗi cạnh gốc được lưu thành một quan hệ Neo4j, gồm loại quan hệ, ID gốc và trạng thái bằng chứng.
Neo4j Community 5.26.0 đã đối chiếu toàn bộ thuộc tính nút và cạnh với CSV. Thống kê loại quan hệ và truy vấn đường đi ngắn nhất chạy bằng Cypher. Các thuật toán xếp hạng và phân cụm chạy bằng NetworkX 3.7 trên dữ liệu đọc lại từ Neo4j. Các điểm được ghi vào thuộc tính nút.

## Thống kê cấu trúc

| Chỉ số | Giá trị |
|---|---:|
| Nút | 1.130 |
| Cạnh trong Neo4j | 13.380 |
| Cặp nút vô hướng duy nhất | 11.669 |
| Bậc trung bình | 20,65 |
| Thành phần liên thông | 19 |
| Nút trong thành phần lớn nhất | 1.109 |
| Nút cô lập | 16 |
| Hệ số phân cụm trung bình | 0,286 |
| Đường kính thành phần lớn nhất | 7 |
| Độ dài đường đi trung bình trong thành phần lớn nhất | 2,71 |
| Số cộng đồng Louvain | 28 |
| Modularity | 0,335 |
| K-core lớn nhất | 19 |
| Mật độ vô hướng | 1,83% |

PageRank dùng đồ thị đơn có hướng, hệ số 0,85. Mỗi quan hệ đồng đội được biểu diễn bằng hai chiều trong phép chiếu PageRank. Độ trung gian, closeness, k-core, Louvain và chỉ số cấu trúc dùng đồ thị đơn vô hướng, không trọng số. Louvain dùng seed 42 và độ phân giải 1. Các chỉ số phản ánh cấu trúc liên kết trong dữ liệu.

## Xếp hạng

### PageRank

| Hạng | Nút | Vai trò | PageRank |
|---:|---|---|---:|
| 1 | Becamex Thành phố Hồ Chí Minh | CLB | 0,020514 |
| 2 | Sài Gòn | CLB | 0,018229 |
| 3 | Hà Nội | CLB | 0,017863 |
| 4 | Thanh Hóa | CLB | 0,015808 |
| 5 | Đà Nẵng | CLB | 0,015320 |
| 6 | Hải Phòng | CLB | 0,015142 |
| 7 | Đồng Nai | CLB | 0,014077 |
| 8 | Bình Dương | CLB | 0,013797 |
| 9 | Công an Hà Nội | CLB | 0,013447 |
| 10 | Hồng Lĩnh Hà Tĩnh | CLB | 0,013232 |

### Độ trung gian

| Hạng | Nút | Vai trò | Độ trung gian |
|---:|---|---|---:|
| 1 | Đội tuyển bóng đá quốc gia Việt Nam | Đội tuyển | 0,078709 |
| 2 | Hoàng Văn Phúc | Cầu thủ & HLV | 0,059801 |
| 3 | Park Hang-seo | Cầu thủ & HLV | 0,051237 |
| 4 | Đội tuyển bóng đá U-23 quốc gia Việt Nam | Đội tuyển | 0,048580 |
| 5 | Nguyễn Hữu Thắng | Cầu thủ & HLV | 0,047522 |
| 6 | Alfred Riedl | Cầu thủ & HLV | 0,031340 |
| 7 | Mai Đức Chung | Cầu thủ & HLV | 0,028814 |
| 8 | Hoàng Anh Tuấn | Cầu thủ & HLV | 0,027974 |
| 9 | Lê Huỳnh Đức | Cầu thủ & HLV | 0,027174 |
| 10 | Phan Thanh Hùng | Cầu thủ & HLV | 0,026320 |

## Đường đi ngắn nhất chạy trong Neo4j

A Hoàng — Phạm Minh Đức — Bùi Hoàng Việt Anh (2 cạnh). Quan hệ theo thứ tự COACHED_PLAYER, COACHED_PLAYER.
Đây là kết quả trên toàn bộ các cạnh đã chuẩn hóa. Hai cạnh trong ví dụ cần được đối chiếu nguồn nếu dùng để kết luận về lịch sử huấn luyện.

## Phạm vi bằng chứng

Tập cạnh khớp hộp thông tin Wikipedia có 2.319 cạnh và 626 nút có ít nhất một cạnh trong tập. Khi bỏ hướng, tập này có 2 thành phần và thành phần lớn nhất có 624 nút.
Các chỉ số trên bảng dùng toàn mạng. Lọc theo bằng chứng trong HTML chỉ thay đổi phần hiển thị. Nếu phân tích riêng tập cạnh khớp nguồn, cần tính lại các điểm trên tập đó.

## Mở trong Neo4j

Gói có `neo4j.dump`, chứa dữ liệu và các điểm thuật toán. Để dùng bản sao này với Neo4j Community 5.26 trên Windows, dừng một phiên Neo4j mới dành riêng cho dự án và chạy lệnh dưới đây từ thư mục cài Neo4j. Thay đường dẫn bằng thư mục chứa `neo4j.dump`.

```powershell
.\bin\neo4j-admin.bat database load neo4j --from-path="C:\duong-dan\thu-muc-giai-nen"
```

Sau khi nạp, khởi động phiên đó và mở Neo4j Browser. Nếu cần nhập thêm vào một cơ sở dữ liệu đang có dữ liệu khác, dùng cách nhập CSV bên dưới.
[Tài liệu Neo4j về dump và load](https://neo4j.com/docs/operations-manual/current/backup-restore/offline-backup/)

Chạy từng lệnh trong `queries.cypher` tại Neo4j Browser. Tab Graph hiển thị nút và cạnh với các truy vấn trả về `n, r, m` hoặc `p`.
Để nhập vào một Neo4j đang chạy, cài các gói `neo4j networkx scipy`, đặt biến môi trường `NEO4J_USER` và `NEO4J_PASSWORD` nếu máy chủ bật xác thực, rồi chạy lệnh sau trong thư mục giải nén.

```powershell
python analyze_clean.py --uri bolt://127.0.0.1:7687 --database neo4j
```

Mỗi quan hệ đồng đội có một chiều lưu trữ vật lý trong Neo4j và thuộc tính `directed = false`. Trong Cypher, mẫu `-[r:TEAMMATE_AT_CLUB]-` cho phép truy vấn hai chiều.

## Các tệp kết quả

- `node_metrics.csv` chứa điểm và cộng đồng của từng nút.
- `stats.json` chứa số liệu cấu trúc và các phép đối chiếu Neo4j.
- `rankings.png` so sánh thứ hạng theo PageRank và độ trung gian.
- `vn_football_network.html` mở trong trình duyệt để tìm tên, chọn nút và lọc quan hệ.
- `queries.cypher` chứa truy vấn mẫu. Hai CSV, mã Python và mẫu HTML cho phép tái chạy.
