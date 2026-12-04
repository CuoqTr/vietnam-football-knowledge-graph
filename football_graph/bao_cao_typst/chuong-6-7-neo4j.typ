#let result-table(columns, ..cells) = table(
  columns: columns,
  align: left + horizon,
  inset: (x: 7pt, y: 5pt),
  stroke: (x: none, y: 0.45pt + rgb("d4dfe6")),
  fill: (_, y) => if y == 0 { rgb("e5eff4") } else if calc.odd(y) { rgb("f7f9fa") },
  ..cells,
)

= Mạng kết quả

== Quy mô và thành phần thực thể

Từ hai tệp CSV đã chuẩn hóa ở Chương 5, mạng bóng đá Việt Nam thu được gồm 1.130 nút và 13.380 quan hệ thuộc 15 loại. Trong Neo4j, mỗi nút biểu diễn một thực thể và mỗi cạnh biểu diễn một quan hệ đã được gán nhãn. Hai quan hệ có thể nối cùng một cặp nút khi chúng mô tả các vai trò hoặc hoạt động khác nhau.

#figure(
  result-table((1.8fr, 0.7fr, 0.7fr),
    table.header([*Nhóm thực thể*], [*Số nút*], [*Tỷ lệ*]),
    [Chỉ có vai trò cầu thủ], [900], [79,65%],
    [Chỉ có vai trò huấn luyện viên], [5], [0,44%],
    [Có cả hai vai trò], [108], [9,56%],
    [Câu lạc bộ], [104], [9,20%],
    [Đội tuyển], [13], [1,15%],
    [*Tổng*], [*1.130*], [*100,00%*],
  ),
  supplement: [Bảng],
  caption: [Phân bố nút theo nhóm thực thể. Nguồn: `node_metrics.csv`.],
) <neo4j-result-node-types>

== Phân bố quan hệ

#figure(
  result-table((1.45fr, 1.55fr, 0.55fr),
    table.header([*Quan hệ*], [*Loại cạnh trong Neo4j*], [*Số cạnh*]),
    [Đồng đội tại CLB], [`TEAMMATE_AT_CLUB`], [3.682],
    [HLV huấn luyện cầu thủ], [`COACHED_PLAYER`], [3.266],
    [Thi đấu tại CLB], [`PLAYED_FOR`], [1.483],
    [Trọng dụng ở đội tuyển], [`FAVORED_IN_NATIONAL_TEAM`], [1.275],
    [HLV triệu tập cầu thủ], [`CALLED_UP_PLAYER`], [832],
    [Mười loại còn lại], [—], [2.842],
    [*Tổng*], [—], [*13.380*],
  ),
  supplement: [Bảng],
  caption: [Năm loại quan hệ có nhiều cạnh nhất. Nguồn: thống kê Cypher trong `stats.json`.],
) <neo4j-result-edge-types>

Năm loại quan hệ trong bảng chiếm 78,76% tổng số cạnh. Riêng quan hệ đồng đội và quan hệ HLV huấn luyện cầu thủ chiếm 51,93%. Khi phân tích toàn mạng, mật độ cao của hai nhóm cạnh này có thể ảnh hưởng đến những nút và cộng đồng nổi bật. Nhãn trọng dụng mô tả cách phân loại trong bộ dữ liệu, vì vậy số cạnh thuộc nhãn này phản ánh số bản ghi đã thu thập và gán nhãn.

== Biểu diễn mạng và phạm vi dữ liệu

#figure(
  image("hinh-neo4j/mang-ket-qua.png", width: 100%),
  supplement: [Hình],
  caption: [Mạng bóng đá Việt Nam sau chuẩn hóa. Các đường biểu diễn 11.669 cặp nút duy nhất khi bỏ hướng. Nguồn: `vn_football_network.html`.],
) <neo4j-result-overview>

@neo4j-result-overview dùng màu để phân biệt nhóm thực thể. Những nút có nhiều hàng xóm được vẽ lớn hơn. Bản HTML cho phép tìm theo tên hoặc mã, lọc theo loại quan hệ và xem đầu mút của từng cạnh. Khi nhiều cạnh Neo4j nối cùng một cặp nút, hình tổng quan chỉ vẽ một đường giữa hai nút đó để hạn chế chồng lấp.

Trong toàn bộ 13.380 cạnh, có 2.319 cạnh mang trạng thái khớp với hộp thông tin Wikipedia đã lưu. Nếu chỉ hiển thị tập cạnh này, còn 626 nút có quan hệ, chia thành hai thành phần với 624 và 2 nút khi bỏ hướng. Chương 7 tính chỉ số trên toàn mạng chuẩn hóa. Việc lọc bằng chứng trong HTML chỉ thay đổi phần hiển thị và giữ nguyên các điểm đã tính.

= Phân tích mạng kết quả

== Phương pháp phân tích

Chương trình xây dựng hai đồ thị đơn, không trọng số, từ các quan hệ đã lưu trong Neo4j. Hai cạnh được gộp trong phép chiếu nếu chúng nối cùng một cặp nút theo quy tắc của đồ thị đích. Mười sáu nút cô lập vẫn có mặt trong các đồ thị phân tích.

#figure(
  result-table((1.05fr, 0.7fr, 1.65fr),
    table.header([*Biểu diễn*], [*Số liên kết*], [*Mục đích*]),
    [Quan hệ trong Neo4j], [13.380], [Lưu từng bản ghi có ID riêng, thống kê loại cạnh và truy vấn Cypher.],
    [Đồ thị đơn có hướng], [15.523], [Tính PageRank với hệ số 0,85. Mỗi cạnh đồng đội đóng góp hai chiều trước khi gộp các cặp trùng.],
    [Đồ thị đơn vô hướng], [11.669], [Tính bậc, độ trung gian, độ gần, k-core và cộng đồng Louvain.],
  ),
  supplement: [Bảng],
  caption: [Đơn vị đếm trong ba biểu diễn của cùng bộ dữ liệu. Nguồn: `stats.json`.],
) <neo4j-result-projections>

Các chỉ số trung tâm và phân cụm được tính bằng NetworkX 3.7. Chương trình ghi điểm từng nút vào Neo4j để có thể kết hợp chúng với truy vấn về thực thể và quan hệ.

== Cấu trúc liên thông

#figure(
  result-table((1fr, 29mm),
    table.header([*Chỉ số trên đồ thị đơn vô hướng*], [*Giá trị*]),
    [Mật độ], [1,83%],
    [Bậc trung bình], [20,65],
    [Hệ số phân cụm cục bộ trung bình], [0,286],
    [Số thành phần liên thông], [19],
    [Số nút trong thành phần lớn nhất], [1.109],
    [Số nút cô lập], [16],
    [Độ dài đường đi ngắn nhất trung bình trong thành phần lớn nhất], [2,71],
    [Đường kính của thành phần lớn nhất], [7],
  ),
  supplement: [Bảng],
  caption: [Thống kê cấu trúc trên toàn mạng và thành phần liên thông lớn nhất. Nguồn: `stats.json`.],
) <neo4j-result-structure>

Thành phần lớn nhất chứa 98,14% số nút. Phần còn lại gồm hai thành phần có 3 và 2 nút cùng 16 nút cô lập. Mật độ 1,83% cho thấy các liên kết trực tiếp chỉ chiếm một phần nhỏ số cặp có thể hình thành. Tuy vậy, khi xét các nút trong thành phần lớn nhất, một đường đi ngắn nhất đi qua trung bình 2,71 cạnh. Các con số này mô tả khả năng kết nối theo dữ liệu đã thu thập, trong đó một đường đi có thể ghép các loại quan hệ và các giai đoạn khác nhau.

== Các nút trung tâm

#figure(
  image("hinh-neo4j/xep-hang.png", width: 100%),
  supplement: [Hình],
  caption: [Tám nút đứng đầu theo PageRank và độ trung gian. Hai biểu đồ dùng thang đo riêng. Nguồn: `node_metrics.csv`.],
) <neo4j-result-centrality>

PageRank phản ánh vị trí của một nút theo các liên kết đi vào và điểm của những nút gửi liên kết. Becamex Thành phố Hồ Chí Minh đứng đầu với 0,020514, tiếp theo là Sài Gòn (0,018229) và Hà Nội (0,017863). Trong cách mã hóa của mạng, nhiều quan hệ như thi đấu hoặc đào tạo trẻ hướng từ cầu thủ về CLB. Chiều này giúp giải thích vì sao các CLB chiếm những vị trí đầu trong bảng PageRank.

Độ trung gian đo mức độ một nút nằm trên các đường đi ngắn nhất giữa những nút khác. Đội tuyển bóng đá quốc gia Việt Nam đứng đầu với 0,078709, tiếp theo là Hoàng Văn Phúc (0,059801) và Park Hang-seo (0,051237). Đội tuyển quốc gia cũng có bậc cao nhất với 275 hàng xóm và độ gần cao nhất với 0,529659. Độ gần phản ánh khoảng cách từ nút đang xét tới các nút có thể đi đến, có hiệu chỉnh theo phạm vi liên thông.

Phân rã k-core cho thấy lõi cao nhất có $k = 19$ và gồm 242 nút. Mỗi nút trong lõi này có ít nhất 19 hàng xóm ngay trong lõi. Kết quả này mô tả mức liên kết nội bộ của một tập nút và bổ sung cho bảng xếp hạng từng thực thể.

== Cộng đồng và đường đi minh họa

Louvain được chạy trên đồ thị đơn vô hướng với độ phân giải 1 và seed 42. Thuật toán tìm được 28 cộng đồng, trong đó 16 nhóm tương ứng với 16 nút cô lập. Mười nhóm nhiều nút nhất có quy mô lần lượt là 202, 141, 139, 137, 128, 92, 86, 77, 58 và 49. Hai nhóm còn lại có 3 và 2 nút. Modularity của phân hoạch đạt 0,335. Trong nhóm lớn nhất có 191 nút người, 9 CLB và 2 đội tuyển, cho thấy một cộng đồng có thể gồm nhiều loại thực thể.

Truy vấn đường đi ngắn nhất trong Neo4j, khi bỏ qua chiều cạnh, trả về một đường đi từ A Hoàng đến Bùi Hoàng Việt Anh qua Phạm Minh Đức. Đường đi dài 2 cạnh và cả hai cạnh có nhãn `COACHED_PLAYER`. Ví dụ cho thấy cách một nút HLV có thể nối hai cầu thủ trong đồ thị. Hai cạnh trong ví dụ vẫn cần đối chiếu nguồn để xác nhận các quan hệ huấn luyện tương ứng.

Các bảng xếp hạng và cộng đồng phụ thuộc vào cách mã hóa hướng cạnh, loại quan hệ và độ bao phủ của dữ liệu. Nếu giới hạn phân tích vào một loại quan hệ, một giai đoạn hoặc tập cạnh đã đối chiếu nguồn, cần tạo lại đồ thị và tính lại các chỉ số trên phạm vi đó.
