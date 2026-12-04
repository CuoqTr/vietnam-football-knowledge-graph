// Đặt sau tiêu đề Phần 2 trong tệp Typst chính.
// Thay nội dung từ Mục 2.1 đến ngay trước Mục 2.4.

#let football-data-table(columns, ..cells) = table(
  columns: columns,
  align: left + horizon,
  inset: (x: 7pt, y: 5pt),
  stroke: (x: none, y: 0.45pt + rgb("d4dfe6")),
  fill: (_, y) => if y == 0 { rgb("e5eff4") } else if calc.odd(y) { rgb("f7f9fa") },
  ..cells,
)

== Stack công nghệ sử dụng

*Tầng thu thập dữ liệu tự động.* Nhóm sử dụng Hermes Agent, tác nhân mã nguồn mở của Nous Research, kết hợp mô hình ngôn ngữ Longcat 2.5 theo cấu hình thu thập được ghi trong báo cáo. Yêu cầu giao cho tác nhân có thể tóm tắt theo trình tự sau.

1. Bắt đầu từ trang Wikipedia của Giải bóng đá Vô địch Quốc gia Việt Nam (V.League)#footnote[#link("https://vi.wikipedia.org/wiki/Giải_bóng_đá_Vô_địch_Quốc_gia_Việt_Nam")[Trang Wikipedia của giải đấu].] và lần theo các trang liên quan đến cầu thủ, HLV, CLB và đội tuyển.
2. Đọc Infobox để lấy thông tin có cấu trúc về lịch sử thi đấu, huấn luyện và đội tuyển. Đọc các mục văn bản về sự nghiệp câu lạc bộ và sự nghiệp quốc gia để nhận diện ngữ cảnh như được đôn lên đội một, chuyển CLB, cho mượn hoặc triệu tập dưới thời một HLV.
3. Xuất hai tệp CSV thô. Tệp `vn_football_nodes_n.csv` ghi mã, tên, URL và loại thực thể. Tệp `vn_football_edges_n.csv` ghi mã cạnh, mã nguồn, mã đích và nhãn quan hệ ban đầu.

*Tầng tiền xử lý và phân tích mạng.* Python dùng mô-đun `csv` để đọc và ghi tệp CSV, cùng `unicodedata` để chuẩn hóa tên về Unicode NFC. Sau khi dữ liệu đã nhập được đối chiếu trong Neo4j, NetworkX tính bậc nút (degree), độ trung gian (betweenness), PageRank và phân cụm Louvain. Các chỉ số được xuất thành bảng và ghi lại vào Neo4j dưới dạng thuộc tính nút.

*Tầng cơ sở dữ liệu đồ thị.* Thực nghiệm dùng Neo4j Community Edition 5.26.0 ở chế độ nhúng (embedded). Cypher dùng `UNWIND` để xử lý danh sách bản ghi theo lô, `MATCH` để tìm đầu mút khi nạp cạnh và `MERGE` để tìm hoặc tạo nút và quan hệ theo định danh. Quy trình nạp được trình bày ở Mục 2.3.

*Tầng trực quan hóa.* Chương trình Python đưa dữ liệu mạng, tọa độ bố cục và kết quả phân tích vào mẫu HTML để xuất `vn_football_network.html`. JavaScript và HTML5 Canvas vẽ đồ thị trong trình duyệt. Giao diện cho phép tìm nút theo tên hoặc ID, xem các nút lân cận và lọc cạnh theo loại quan hệ hoặc trạng thái bằng chứng.

#block(width: 100%, fill: rgb("f7f9fa"), stroke: 0.45pt + rgb("d4dfe6"), inset: 8pt)[
  #align(center)[
    Wikipedia → Hermes Agent + Longcat 2.5 → Hai CSV thô \
    ↓ \
    Python tiền xử lý → Hai CSV sạch → Neo4j \
    ↓ \
    NetworkX → HTML tương tác
  ]
]

== Tiền xử lý dữ liệu

Dữ liệu đầu vào gồm `vn_football_nodes_n.csv` với 1.145 nút và `vn_football_edges_n.csv` với 13.427 dòng cạnh. Mỗi dòng trong bảng cạnh tham chiếu đến hai thực thể trong bảng nút bằng mã định danh. Mã định danh được dùng để ghép hai bảng vì các thực thể có thể trùng tên hiển thị. Quy trình tiền xử lý chuẩn hóa bảng nút trước, sau đó dùng ánh xạ mã định danh để cập nhật bảng cạnh. Hai tệp kết quả được kiểm tra trước khi nhập vào Neo4j.

=== Chuẩn hóa thực thể

Tên hiển thị được chuẩn hóa về dạng Unicode NFC và loại khoảng trắng thừa. URL được làm sạch khoảng trắng ở hai đầu. Loại thực thể được thống nhất thành `Person`, `Club` hoặc `NationalTeam`. Hai thuộc tính `has_player_role` và `has_coach_role` cho phép lưu cả hai vai trò trên cùng một nút người.

Quy trình loại 8 bản ghi vì thực thể nằm ngoài phạm vi hoặc trang nguồn chưa định danh được thực thể cần thu thập. Ba ví dụ minh họa cho các lỗi ở bảng nút được nêu dưới đây.

- `P00919` (*Bóng đá*) được gán vai trò cầu thủ dù trang Wikipedia mô tả một môn thể thao.
- `P00925` (*Các đội tuyển bóng đá quốc gia Việt Nam năm 2026*) là trang tổng hợp theo năm và được gán vai trò cầu thủ.
- `CLB00043` (*Hà Tây*) có URL trỏ đến trang định hướng. URL này chưa xác định được câu lạc bộ tương ứng.

Khi xác định các bản ghi cùng chỉ một thực thể, chương trình chọn một mã đại diện và giữ các mã gốc trong `original_node_ids`. Bảy dòng bí danh được gộp. Các ví dụ sau thể hiện ánh xạ từ mã bí danh sang mã đại diện.

- `CLB00100` (SHB Đà Nẵng) → `CLB00029` (Đà Nẵng).
- `CLB00042` (Hà Nội T&T) → `CLB00038` (Hà Nội).
- `CLB00131` (Xi măng Hải Phòng) → `CLB00046` (Hải Phòng).
- `PHLV00033` (Miura Toshiya) → `HLV00006` (Toshiya Miura). Hai bản ghi dùng thứ tự họ và tên khác nhau.

Các bản ghi có cùng trang Wikipedia nhưng còn nghi vấn về danh tính hoặc lịch sử đổi tên được giữ riêng và đánh dấu để rà soát.

=== Chuẩn hóa quan hệ

Hai đầu mút của mỗi cạnh được thay bằng mã đại diện sau bước gộp nút. Tiếp theo, loại và chiều của cạnh được xác định theo ngữ nghĩa của nhãn gốc và vai trò của các đầu mút.

#figure(
  table(
    columns: (1fr, 1.45fr),
    align: left + horizon,
    inset: 5pt,
    stroke: (x: none, y: 0.45pt + rgb("d4dfe6")),
    fill: (_, y) => if y == 0 { rgb("e5eff4") },
    table.header([*Trường hợp*], [*Cách chuẩn hóa*]),
    [Chuyển nhượng hoặc cho mượn],
    [Tách quan hệ cầu thủ → CLB khỏi quan hệ CLB → CLB. Ví dụ, `LOANED_TO` nối cầu thủ với CLB nhận mượn, còn `LOAN_BETWEEN_CLUBS` nối CLB nguồn với CLB đích.],
    [Triệu tập hoặc liên hệ với đội tuyển],
    [Tách `CALLED_UP_PLAYER` (HLV → cầu thủ) khỏi `NATIONAL_TEAM_AFFILIATION` (cầu thủ → đội tuyển). Cạnh liên hệ với đội tuyển chưa đủ để xác định một đợt triệu tập cụ thể.],
    [Đồng đội tại CLB],
    [Đánh dấu `TEAMMATE_AT_CLUB` là quan hệ vô hướng. Sắp xếp hai mã đầu mút để hai biểu diễn đảo chiều có cùng khóa.],
  ),
  supplement: [Bảng],
  caption: [Một số quy tắc chuẩn hóa loại và chiều quan hệ.],
) <preprocess-relation-rules>

Cạnh được xác định trùng theo bộ ba gồm mã nguồn, mã đích và loại quan hệ sau chuẩn hóa. Trong 25 dòng trùng được gộp, mã cạnh gốc được lưu vào `original_edge_ids` để truy vết. Hai cạnh có cùng đầu mút nhưng khác loại quan hệ được giữ riêng. Quy trình loại thêm 22 cạnh, gồm 11 cạnh tham chiếu đến nút đã bị loại, 2 cạnh tự nối phát sinh sau khi gộp nút và 9 cạnh có nút nguồn chưa được gán vai trò HLV theo yêu cầu của loại quan hệ.

=== Kiểm tra và xuất dữ liệu

Sau khi chuẩn hóa, chương trình kiểm tra tính duy nhất của mã nút và mã cạnh, sự tồn tại của hai đầu mút, cạnh tự nối và các bộ ba quan hệ trùng. Bộ dữ liệu cuối cùng gồm 1.130 nút và 13.380 cạnh thuộc 15 loại quan hệ. Trong số đó, 16 nút hợp lệ không có cạnh vẫn được giữ lại và đánh dấu bằng `is_isolated`.

Kết quả được xuất thành `vn_football_nodes_clean.csv` và `vn_football_edges_clean.csv`. Bảng cạnh giữ nhãn gốc, trạng thái bằng chứng và thông tin nguồn hoặc thời gian khi có. Những trường hợp cần rà soát có thể được lọc theo trạng thái, qua đó tách việc kiểm tra cấu trúc dữ liệu khỏi việc kiểm chứng nội dung của từng quan hệ.

#figure(
  football-data-table((1.65fr, 0.7fr, 0.7fr),
    table.header([*Giai đoạn*], [*Nút*], [*Cạnh*]),
    [Trước chuẩn hóa], [1.145], [13.427],
    [Sau chuẩn hóa], [1.130], [13.380],
  ),
  supplement: [Bảng],
  caption: [Quy mô dữ liệu trước và sau chuẩn hóa. Nguồn: hai cặp tệp CSV của đề tài.],
) <neo4j-clean-counts>

== Thiết kế mô hình đồ thị và nhập dữ liệu vào Neo4j

=== Mô hình nút và quan hệ trong Neo4j

Mọi nút mang nhãn `VNFootballClean` và thuộc bộ dữ liệu `vn_football_clean_20261109`. Các nhãn `Person`, `Club` và `NationalTeam` phân biệt người, câu lạc bộ và đội tuyển. Với nút người, `Player` và `Coach` là hai nhãn vai trò có thể cùng tồn tại trên một nút. Bản nhập gồm 1.013 nút người, 104 CLB và 13 đội tuyển.

#figure(
  football-data-table((0.65fr, 1.35fr, 1.7fr),
    table.header([*Đối tượng*], [*Định danh và loại*], [*Thông tin giữ để đối chiếu*]),
    [Nút], [`dataset`, `id`, `entity_type`], [Tên, URL Wikipedia, vai trò, trạng thái rà soát và ID nút gốc.],
    [Quan hệ], [`dataset`, `id`, hai đầu mút và loại quan hệ Cypher], [Nhãn và ID cạnh gốc, hướng logic, trạng thái bằng chứng, URL và thời gian khi có.],
  ),
  supplement: [Bảng],
  caption: [Các trường chính trong mô hình dữ liệu Neo4j. Nguồn: `analyze_clean.py`.],
) <neo4j-clean-schema>

Mỗi dòng trong CSV cạnh được ánh xạ thành một quan hệ Neo4j. Với quan hệ đồng đội, Neo4j vẫn lưu một chiều vật lý cho mỗi cặp và dùng thuộc tính `directed = false` để ghi nhận ngữ nghĩa đối xứng. Truy vấn dùng mẫu `-[r:TEAMMATE_AT_CLUB]-` để tra cứu đồng đội từ cả hai phía.

=== Quy trình nhập dữ liệu

Chương trình Python đọc hai CSV sạch và gửi danh sách bản ghi vào Cypher dưới dạng tham số. Trước khi nạp, chương trình tạo ràng buộc duy nhất trên cặp thuộc tính `dataset` và `id`. Các nút được nạp trước để Neo4j có thể tìm đúng đầu mút khi nạp quan hệ. Chương trình nhóm nút theo tổ hợp nhãn, dùng `UNWIND` để duyệt danh sách và `MERGE` theo cặp khóa của nút.
```cypher
CREATE CONSTRAINT vn_football_clean_id IF NOT EXISTS
FOR (n:VNFootballClean) REQUIRE (n.dataset, n.id) IS UNIQUE;
```

Chương trình nhóm cạnh theo loại quan hệ và xử lý tối đa 750 dòng trong mỗi lô. `UNWIND` tách danh sách tham số thành các dòng, `MATCH` tra hai đầu mút, còn `MERGE` tìm hoặc tạo quan hệ theo loại, ID và cặp đầu mút đã xác định. `SET` cập nhật các thuộc tính của quan hệ. Khi chạy lại với cùng dữ liệu đầu vào, `MERGE` khớp các bản ghi đã có theo cùng định danh. Đoạn lệnh dưới đây minh họa bước nhập nhóm quan hệ thi đấu tại CLB.

```cypher
UNWIND $rows AS row
MATCH (a:VNFootballClean {dataset: $dataset, id: row.source})
MATCH (b:VNFootballClean {dataset: $dataset, id: row.target})
MERGE (a)-[r:PLAYED_FOR {dataset: $dataset, id: row.id}]->(b)
SET r += row;
```

Tài liệu tham chiếu cú pháp Cypher. #link("https://neo4j.com/docs/cypher-manual/current/clauses/unwind/")[UNWIND] · #link("https://neo4j.com/docs/cypher-manual/current/clauses/merge/")[MERGE]

