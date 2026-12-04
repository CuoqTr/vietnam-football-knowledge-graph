#let neo4j-table(columns, ..cells) = table(
  columns: columns,
  align: left + horizon,
  inset: (x: 7pt, y: 5pt),
  stroke: (x: none, y: 0.45pt + rgb("d4dfe6")),
  fill: (_, y) => if y == 0 { rgb("e5eff4") } else if calc.odd(y) { rgb("f7f9fa") },
  ..cells,
)

= Xử lý dữ liệu và nhập vào Neo4j

== Dữ liệu đầu vào và kết quả chuẩn hóa

Dữ liệu đầu vào gồm danh sách thực thể và danh sách quan hệ trong mạng bóng đá Việt Nam. Bản ban đầu gồm 1.145 nút và 13.427 dòng cạnh. Sau rà soát, hai tệp `vn_football_nodes_clean.csv` và `vn_football_edges_clean.csv` được dùng để nhập vào Neo4j. Mã định danh là khóa ghép giữa hai tệp vì các thực thể có thể trùng tên hiển thị.

#figure(
  neo4j-table((1.65fr, 0.7fr, 0.7fr),
    table.header([*Giai đoạn*], [*Nút*], [*Cạnh*]),
    [Trước chuẩn hóa], [1.145], [13.427],
    [Sau chuẩn hóa], [1.130], [13.380],
  ),
  supplement: [Bảng],
  caption: [Quy mô dữ liệu trước và sau chuẩn hóa. Nguồn: hai cặp tệp CSV của đề tài.],
) <neo4j-clean-counts>

Ở bảng nút, 8 mục bị loại do không biểu diễn đúng thực thể hoặc có trang nguồn không phù hợp. Bảy dòng bí danh được gộp vào các nút tương ứng. Mã trước khi gộp được lưu để truy vết. Các trường hợp cùng trỏ về một trang Wikipedia nhưng còn nghi vấn về danh tính hoặc lịch sử CLB được giữ riêng và đánh dấu cần rà soát.

Ở bảng cạnh, 25 dòng trùng sau chuẩn hóa được gộp. Trong 22 cạnh bị loại, 11 cạnh có đầu mút thuộc các nút đã bị loại, 2 cạnh trở thành cạnh tự nối sau khi gộp nút và 9 cạnh yêu cầu nút nguồn có vai trò HLV nhưng nút đó chưa có vai trò này trong dữ liệu. Cạnh có chung hai đầu mút nhưng khác loại quan hệ vẫn được lưu riêng.

Các nhãn được tách theo ngữ nghĩa. Chẳng hạn, `LOANED_TO` biểu diễn cầu thủ được cho một CLB mượn, còn `LOAN_BETWEEN_CLUBS` nối CLB nguồn với CLB đích. Tương tự, `NATIONAL_TEAM_AFFILIATION` ghi nhận liên hệ giữa cầu thủ và đội tuyển, trong khi `CALLED_UP_PLAYER` biểu diễn quan hệ HLV triệu tập cầu thủ. Một cạnh liên hệ với đội tuyển tự nó không xác định được một đợt triệu tập cụ thể.

== Mô hình nút và quan hệ trong Neo4j

Mọi nút mang nhãn `VNFootballClean` và thuộc bộ dữ liệu `vn_football_clean_20261109`. Các nhãn `Person`, `Club` và `NationalTeam` phân biệt người, câu lạc bộ và đội tuyển. Với nút người, `Player` và `Coach` là hai nhãn vai trò có thể cùng tồn tại trên một nút. Bản nhập gồm 1.013 nút người, 104 CLB và 13 đội tuyển.

#figure(
  neo4j-table((0.65fr, 1.35fr, 1.7fr),
    table.header([*Đối tượng*], [*Định danh và loại*], [*Thông tin giữ để đối chiếu*]),
    [Nút], [`dataset`, `id`, `entity_type`], [Tên, URL Wikipedia, vai trò, trạng thái rà soát và ID nút gốc.],
    [Quan hệ], [`dataset`, `id`, hai đầu mút và loại quan hệ Cypher], [Nhãn và ID cạnh gốc, hướng logic, trạng thái bằng chứng, URL và thời gian khi có.],
  ),
  supplement: [Bảng],
  caption: [Các trường chính trong mô hình dữ liệu Neo4j. Nguồn: `analyze_clean.py`.],
) <neo4j-clean-schema>

Neo4j lưu một bản ghi cho mỗi cạnh CSV, với tổng cộng 15 loại quan hệ. Quan hệ đồng đội có ngữ nghĩa đối xứng. Mỗi cặp đồng đội được lưu một lần với thuộc tính `directed = false`. Khi tra cứu đồng đội theo một trong hai phía, truy vấn dùng mẫu `-[r:TEAMMATE_AT_CLUB]-` để bỏ qua chiều lưu trữ.

#block(breakable: false)[
== Quy trình nhập dữ liệu

Thực nghiệm sử dụng Neo4j Community 5.26.0 ở chế độ nhúng. Chương trình Python đọc CSV, kiểm tra ID và đầu mút, sau đó gửi danh sách bản ghi vào truy vấn Cypher dưới dạng tham số. Các nút được nhập trước để các đầu mút có thể được tra cứu khi nhập quan hệ. Ràng buộc duy nhất được đặt trên cặp thuộc tính `dataset` và `id` của nút.
]

#set raw(tab-size: 2)
```cypher
CREATE CONSTRAINT vn_football_clean_id IF NOT EXISTS
FOR (n:VNFootballClean) REQUIRE (n.dataset, n.id) IS UNIQUE;
```

Chương trình nhóm cạnh theo loại quan hệ và xử lý tối đa 750 dòng trong mỗi lô. `UNWIND` tách danh sách tham số thành các dòng, `MATCH` tra hai đầu mút, còn `MERGE` tìm hoặc tạo quan hệ theo loại, ID và cặp đầu mút đã xác định. Nhờ vậy, khi chạy lại với cùng hai tệp đầu vào, các bản ghi đã có được cập nhật theo cùng định danh. Đoạn lệnh dưới đây minh họa bước nhập nhóm quan hệ thi đấu tại CLB.

```cypher
UNWIND $rows AS row
MATCH (a:VNFootballClean {dataset: $dataset, id: row.source})
MATCH (b:VNFootballClean {dataset: $dataset, id: row.target})
MERGE (a)-[r:PLAYED_FOR {dataset: $dataset, id: row.id}]->(b)
SET r += row;
```

Tài liệu tham chiếu cú pháp Cypher. #link("https://neo4j.com/docs/cypher-manual/current/clauses/unwind/")[UNWIND] · #link("https://neo4j.com/docs/cypher-manual/current/clauses/merge/")[MERGE]

== Kiểm tra sau nhập và phạm vi bằng chứng

Chương trình đọc lại từng nút và quan hệ từ Neo4j. Với nút, phép đối chiếu kiểm tra ID và các thuộc tính đã nhập. Với cạnh, phép đối chiếu kiểm tra ID, đầu nguồn, đầu đích, loại quan hệ và các thuộc tính đi kèm. Số lượng theo từng loại quan hệ được tính lại bằng Cypher và khớp với tệp cạnh.

#figure(
  neo4j-table((1.65fr, 0.7fr, 0.7fr),
    table.header([*Nội dung kiểm tra*], [*CSV sạch*], [*Neo4j*]),
    [Số nút], [1.130], [1.130],
    [Số quan hệ], [13.380], [13.380],
    [Số loại quan hệ], [15], [15],
    [ID trùng, cạnh tự nối hoặc đầu mút thiếu], [0], [0],
  ),
  supplement: [Bảng],
  caption: [Đối chiếu cấu trúc sau nhập. Nguồn: `stats.json` và kiểm tra hai CSV sạch.],
) <neo4j-clean-verification>

Trong 13.380 cạnh, 2.319 cạnh (17,33%) có trạng thái `infobox_source_supported`, tức đã khớp với hộp thông tin Wikipedia trong dữ liệu nguồn đã lưu. Tỷ lệ này đo mức bao phủ của phép đối chiếu nguồn. Để ước lượng độ chính xác của toàn bộ dữ liệu, cần lấy mẫu và kiểm tra độc lập danh tính, loại quan hệ, chiều và thời gian của từng cạnh. Riêng cạnh chuyển nhượng giữa hai CLB chỉ cho biết cặp CLB có liên kết theo một chiều, do bản ghi còn thiếu cầu thủ và thời điểm của từng giao dịch.
