#let report-table(columns, ..cells) = table(
  columns: columns,
  align: left + horizon,
  inset: (x: 7pt, y: 5pt),
  stroke: (x: none, y: 0.45pt + rgb("d4dfe6")),
  fill: (_, y) => if y == 0 { rgb("e5eff4") } else if calc.odd(y) { rgb("f7f9fa") },
  ..cells,
)

= Tiền xử lý dữ liệu và nhập Neo4j

== Dữ liệu đầu vào và cách biểu diễn

Thực nghiệm sử dụng hai tệp `vn_football_nodes.csv` và `vn_football_edges.csv`. Tệp thứ nhất chứa 746 nút, mỗi dòng gồm mã định danh, tên thực thể, URL Wikipedia và loại nút. Tệp thứ hai chứa 9.603 cạnh thuộc 14 loại quan hệ. Mỗi dòng cạnh lưu mã cạnh, mã nút nguồn, mã nút đích và tên quan hệ. ID là khóa dùng để ghép hai bảng, vì tên hiển thị có thể trùng hoặc thay đổi theo cách gọi của từng nguồn.

Mạng được lưu dưới dạng đồ thị có hướng cho phép nhiều cạnh giữa cùng một cặp nút. Chẳng hạn, `E000001` và `E000002` đều nối `P00001` tới `CLB00052`, lần lượt biểu diễn _Đào tạo trẻ tại CLB_ và _Thi đấu tại CLB_. Hai dòng này có ý nghĩa khác nhau dù cùng đầu mút. Chiều từ `node 1` tới `node 2` được giữ khi nhập để có thể truy vấn lại theo cấu trúc của tệp gốc.

#figure(
  block(fill: rgb("edf4f7"), radius: 4pt, inset: 10pt, width: 100%)[
    #set align(center)
    Hai CSV gốc → Kiểm tra toàn vẹn → Tạo đồ thị đơn và tính chỉ số \
    ↓ \
    Nhập đồ thị gốc và chỉ số vào Neo4j → Đối chiếu bản ghi sau nhập
  ],
  supplement: [Hình],
  caption: [Quy trình thực nghiệm trên hai CSV. Nguồn: `analyze.py`, `import_neo4j.py` và kết quả đối chiếu Neo4j.],
) <football-import-flow>

== Rà soát thực thể và ngữ nghĩa quan hệ

Trong hồ sơ rà soát, các URL và chuyển hướng Wikipedia được đối chiếu để phát hiện các dòng có thể cùng chỉ một thực thể. Mã gốc được lưu trong bảng ánh xạ. Việc gộp cần xem xét cả vai trò, cấp đội tuyển và lịch sử đổi tên, nhất là khi một trang Wikipedia được dùng chung cho các thực thể mà mô hình cần phân biệt. Các bản ghi có URL chưa hợp lệ, danh tính chưa rõ hoặc kiểu nút cần kiểm tra được ghi lại để tiếp tục xác minh.

Với cạnh, việc rà soát tập trung vào chiều và bằng chứng cho từng nhãn. Lịch sử đại diện đội tuyển trong Infobox hỗ trợ quan hệ cầu thủ từng thi đấu cho đội tuyển. Quan hệ về một lần triệu tập cụ thể cần văn bản hoặc danh sách có thông tin đợt gọi. Quan hệ đồng đội cần biết hai người cùng thuộc một đội trong những khoảng thời gian giao nhau. Cạnh chuyển nhượng giữa hai CLB cần gắn với cầu thủ và sự kiện nếu muốn phân tích lịch sử chuyển đội.

Bản rà soát riêng có 716 nút và 9.477 cạnh sau chuẩn hóa, trong đó tập con có Infobox hỗ trợ gồm 644 nút và 2.766 cạnh thuộc 6 loại quan hệ. Các số liệu của chương 6 được tính trên hai CSV gốc, với 746 nút và 9.603 cạnh. Cách phân biệt này giữ rõ phạm vi của từng kết quả khi đối chiếu với `audit_new/audit_summary.json`.

== Kiểm tra toàn vẹn và nhập cơ sở dữ liệu

Trước khi nhập, chương trình kiểm tra tính duy nhất của ID và xác nhận mọi đầu cạnh tham chiếu đến một nút hiện hữu. Kiểm tra bộ ba có hướng phát hiện dòng lặp theo tổ hợp nút nguồn, quan hệ và nút đích. Hai cạnh chung đầu mút nhưng mang loại quan hệ khác nhau được tính riêng.

#figure(
  report-table((1fr, 26mm),
    table.header([*Nội dung kiểm tra*], [*Số lỗi*]),
    [ID nút trùng], [0],
    [ID cạnh trùng], [0],
    [Đầu cạnh thiếu nút tương ứng], [0],
    [Cạnh tự nối], [0],
    [Dòng lặp theo bộ ba nguồn, quan hệ và đích], [0],
  ),
  supplement: [Bảng],
  caption: [Kết quả kiểm tra cấu trúc hai CSV gốc. Nguồn: `stats.json`.],
) <football-integrity>

Chương trình dùng trình điều khiển Python để nhập vào Neo4j Community 5.26.0. Mọi nút mang nhãn `VNFootball` và có thuộc tính xác định bộ dữ liệu. Ràng buộc duy nhất trên cặp `dataset` và `id` hỗ trợ tra cứu đầu mút. Các nhãn `Player`, `Coach`, `Club` và `NationalTeam` mô tả vai trò. Một người có cả hai vai trò được lưu dưới dạng một nút mang đồng thời nhãn `Player` và `Coach`.

Các nút được tạo trước. Chương trình sau đó tra hai đầu theo ID để tạo cạnh theo đúng chiều và loại. Ví dụ, _Thi đấu tại CLB_ được ánh xạ thành `PLAYED_FOR`, còn tên quan hệ gốc được lưu trong `relation_vi`. Lệnh `MERGE` giúp lần nhập lại cùng hai tệp giữ nguyên số bản ghi. Sau nhập, chương trình đọc lại từng nút và cạnh, đối chiếu thuộc tính nút, ID cạnh, hai đầu và loại quan hệ với CSV. Kết quả trong `database_verification.json` ghi nhận đủ 746 nút và 9.603 cạnh.

== Chuẩn bị đồ thị cho thuật toán

Từ đồ thị gốc, chương trình xây dựng hai biểu diễn không trọng số. Đồ thị đơn có hướng gồm 8.211 cặp có thứ tự, dùng cho PageRank. Đồ thị đơn vô hướng gồm 8.020 cặp không xét thứ tự, dùng để đo bậc, mật độ, liên thông, đường đi và cộng đồng. Cách chuyển đổi này cho phép phân biệt số quan hệ nghiệp vụ với số hàng xóm khác nhau của một nút. Ví dụ ở mục 5.1 đóng góp hai cạnh khi đếm theo loại quan hệ và một cặp khi tính số hàng xóm.

#figure(
  report-table((1.05fr, 24mm, 1.3fr),
    table.header([*Biểu diễn*], [*Số cạnh*], [*Đơn vị đếm và mục đích*]),
    [Đồ thị gốc có hướng], [9.603], [Bản ghi quan hệ có ID riêng. Dùng để lưu và tra cứu trong Neo4j.],
    [Đồ thị đơn có hướng], [8.211], [Cặp nguồn–đích duy nhất. Dùng để tính PageRank.],
    [Đồ thị đơn vô hướng], [8.020], [Cặp nút duy nhất bỏ qua chiều. Dùng để tính cấu trúc và cộng đồng.],
  ),
  supplement: [Bảng],
  caption: [Đơn vị đếm tương ứng với từng biểu diễn đồ thị. Nguồn: `stats.json`.],
) <football-projections>

= Thống kê, thuật toán và trực quan hóa mạng

== Quy mô và phân bố quan hệ

Trong 746 nút, có 501 nút thuộc loại cầu thủ, 7 huấn luyện viên, 93 người mang cả hai vai trò, 132 CLB và 13 đội tuyển. Như vậy, mạng gồm 601 nút biểu diễn người và 145 nút biểu diễn tổ chức. Do các nhóm thực thể có vai trò khác nhau, việc đọc bảng xếp hạng cần xét thêm loại nút và chiều của quan hệ gắn với nó.

#figure(
  image("hinh/phan-bo-quan-he.png", width: 100%),
  supplement: [Hình],
  caption: [Phân bố 9.603 cạnh theo 14 loại quan hệ trong CSV gốc. Nguồn: `stats.json`.],
) <football-relation-counts>

@football-relation-counts cho thấy _Chịu sự chỉ đạo của HLV_ là nhóm lớn nhất với 2.604 cạnh, tương đương khoảng 27,1% tổng số. Tiếp theo là _Thi đấu tại CLB_ với 1.487 cạnh và _Triệu tập đội tuyển quốc gia_ với 1.461 cạnh. Ba nhóm này cộng lại chiếm khoảng 57,8% số cạnh. Tần suất phản ánh cách dữ liệu được thu thập và gán nhãn. Những nhóm ít bản ghi, như _Trọng dụng tại CLB_ với 2 cạnh, cần được đọc trong phạm vi bao phủ của bộ dữ liệu.

== Cấu trúc liên thông

#figure(
  report-table((1fr, 32mm),
    table.header([*Chỉ số*], [*Kết quả*]),
    [Mật độ đồ thị đơn có hướng], [1,48%],
    [Mật độ đồ thị đơn vô hướng], [2,89%],
    [Số hàng xóm trung bình], [21,50],
    [Thành phần liên thông yếu], [36],
    [Nút trong thành phần lớn nhất], [711],
    [Nút cô lập], [35],
    [Hệ số phân cụm cục bộ trung bình], [0,3214],
    [Độ dài đường đi ngắn nhất trung bình trong thành phần lớn nhất], [2,43],
    [Đường kính thành phần lớn nhất], [6],
  ),
  supplement: [Bảng],
  caption: [Các chỉ số cấu trúc của mạng. Chỉ số đường đi tính trên thành phần lớn nhất. Nguồn: `stats.json`.],
) <football-structure>

Khoảng 95,3% số nút nằm trong một thành phần liên thông khi bỏ qua chiều cạnh. Phần còn lại gồm 35 nút cô lập. Mật độ vô hướng 2,89% cho thấy chỉ một phần nhỏ các cặp nút có liên kết trực tiếp, trong khi khoảng cách ngắn nhất trung bình trong thành phần lớn nhất là 2,43 cạnh. Hai kết quả này phù hợp với sự hiện diện của các nút có nhiều hàng xóm. Đội tuyển bóng đá quốc gia Việt Nam có 275 hàng xóm và đội tuyển U-23 có 252 hàng xóm trong đồ thị đơn vô hướng.

Các đường đi trên được tính từ cấu trúc của toàn bộ dữ liệu. Một đường đi có thể nối qua CLB, đội tuyển và người, đồng thời gộp những quan hệ thuộc các giai đoạn khác nhau. Do đó, khoảng cách trong đồ thị mô tả mức độ kết nối giữa các bản ghi trong bộ dữ liệu.

== Xác định các nút trung tâm

PageRank được tính trên đồ thị có hướng với hệ số suy giảm 0,85. Chỉ số này tăng khi một nút nhận liên kết từ các nút có điểm cao. Độ trung gian (_betweenness_) được tính trên đồ thị vô hướng và đo mức độ một nút nằm trên các đường đi ngắn nhất giữa những nút khác. Độ gần (_closeness_) phản ánh khoảng cách đến các nút có thể đi tới, có hiệu chỉnh theo phạm vi liên thông. Phân rã k-core xác định các lớp lõi theo số hàng xóm còn lại trong từng đồ thị con, với giá trị lõi cao nhất là 19.

#figure(
  image("hinh/xep-hang.png", width: 100%),
  supplement: [Hình],
  caption: [Năm nút đứng đầu theo PageRank và độ trung gian. Hai biểu đồ dùng thang đo riêng. Nguồn: `node_metrics.csv`.],
) <football-ranking>

CLB Thành phố Hồ Chí Minh (`CLB00120`) đứng đầu PageRank với 0,036673, tiếp theo là Xi măng Xuân Thành Sài Gòn với 0,033270 và Hà Nội với 0,031121. Trong bảng độ trung gian, đội tuyển bóng đá quốc gia Việt Nam đứng đầu với 0,104870, tiếp theo là U-23 Việt Nam với 0,067073 và CLB Huế với 0,038778. Sự khác nhau giữa hai thứ hạng phản ánh hai câu hỏi phân tích. PageRank chú trọng các liên kết đi vào theo chiều của dữ liệu, còn độ trung gian chú trọng vai trò nối các vùng của mạng khi xét đường đi.

Các thuật toán được chạy bằng NetworkX. Các điểm số và mã cộng đồng sau đó được lưu thành thuộc tính nút trong Neo4j để sắp xếp và truy vấn bằng Cypher. Nhờ vậy, có thể kết hợp chỉ số với loại thực thể hoặc xem những cạnh gốc của một nút có thứ hạng cao.

== Phát hiện cộng đồng và khám phá đồ thị

Louvain được chạy trên đồ thị đơn vô hướng với tham số độ phân giải bằng 1 và seed bằng 42. Thuật toán tìm được 42 cộng đồng, trong đó có 7 nhóm gồm nhiều nút với kích thước lần lượt là 191, 140, 123, 96, 75, 69 và 17. Ba mươi lăm cộng đồng còn lại tương ứng với các nút cô lập. Modularity của phân hoạch đạt khoảng 0,287. Các nhóm được xác định từ cấu trúc liên kết, nên để giải thích từng nhóm cần xem thành phần nút và những loại cạnh xuất hiện trong nhóm.

#figure(
  image("hinh/toan-mang.png", width: 100%),
  supplement: [Hình],
  caption: [Sơ đồ toàn mạng. Màu thể hiện cộng đồng Louvain, kích thước nút theo PageRank. Dải nút xám là 35 nút cô lập. Nguồn: kết quả kết xuất từ đồ thị phân tích.],
) <football-network>

Ở @football-network, các cạnh được vẽ giữa những cặp nút duy nhất để dễ quan sát. Sơ đồ HTML hỗ trợ tìm theo tên hoặc ID, lọc theo loại nút và loại quan hệ, phóng to và xem các quan hệ gốc có hướng. Ví dụ, khi chọn nút đội tuyển bóng đá quốc gia Việt Nam, giao diện hiển thị 275 hàng xóm và 283 quan hệ gốc. Chênh lệch này minh họa sự khác nhau giữa đếm đối tác liên kết và đếm từng bản ghi quan hệ.

#figure(
  image("hinh/tra-cuu-nut.png", width: 100%),
  supplement: [Hình],
  caption: [Tra cứu nút đội tuyển bóng đá quốc gia Việt Nam trên sơ đồ tương tác. Bảng bên phải liệt kê các chỉ số và các cạnh gốc theo chiều. Nguồn: ảnh chụp `network.html`.],
) <football-viewer>

== Đối chiếu kết quả trên Neo4j

Giao diện ở @football-viewer cho phép đọc từng dòng quan hệ. Chẳng hạn, bản ghi `E000006` biểu diễn một cạnh từ đội tuyển quốc gia Việt Nam tới A Hoàng theo chiều và nhãn trong CSV. Từ ID cạnh có thể tra lại cùng bản ghi trong Neo4j. Các truy vấn lưu trong `queries.cypher` cũng cho phép kiểm tra số lượng theo loại và xem vùng lân cận trực tiếp của đội tuyển.

Trong số chín truy vấn đã được kiểm tra, truy vấn đường đi ngắn nhất tìm được đường dài một cạnh giữa hai nút CLB Hà Nội (`CLB00038`) và Thành phố Hồ Chí Minh (`CLB00120`) khi bỏ qua chiều cạnh. Đây là ví dụ ở cấp cặp nút, bổ sung cho chỉ số 2,43 cạnh trung bình được tính trên thành phần lớn nhất. Kết quả thực thi được lưu trong `neo4j_query_results.json`.

= Kết luận và đánh giá mức độ hoàn thành

== Kết quả đạt được

Đề tài đã biểu diễn các quan hệ bóng đá dưới dạng đồ thị có hướng gồm 746 nút, 9.603 cạnh và 14 nhãn quan hệ. Dữ liệu được nhập vào Neo4j và đối chiếu với hai CSV theo từng bản ghi. Các kiểm tra cấu trúc xác nhận ID duy nhất và các đầu cạnh hợp lệ. Các truy vấn Cypher đã được chạy để kiểm tra số lượng, thống kê theo loại, xếp hạng theo điểm đã lưu và minh họa đường đi ngắn nhất.

Phân tích mạng cho thấy phần lớn các thực thể nằm trong một thành phần liên thông, đồng thời các chỉ số trung tâm làm nổi bật những vai trò khác nhau của CLB và đội tuyển. Phân hoạch Louvain cung cấp bảy cụm có nhiều nút để tiếp tục khảo sát. Sơ đồ toàn mạng cho phép quan sát cấu trúc chung, còn giao diện HTML cho phép truy từ một nút hoặc cụm về các quan hệ cụ thể trong dữ liệu.

== Những vấn đề còn hạn chế

Hai CSV gốc thiếu thời gian hiệu lực và dẫn chứng riêng cho từng cạnh. Vì vậy, kết quả hiện tại phù hợp với phân tích cấu trúc của mạng tổng hợp. Những câu hỏi như hai cầu thủ có cùng thi đấu tại một CLB trong một mùa cụ thể hay một cầu thủ được trọng dụng dưới nhiệm kỳ nào đòi hỏi dữ liệu bổ sung. Một số thực thể cần tiếp tục kiểm tra tên gọi, chuyển hướng và lịch sử đổi tên để tránh gộp nhầm hoặc giữ trùng.

Việc đối chiếu sau nhập đánh giá tính toàn vẹn giữa CSV và Neo4j. Độ chính xác của quan hệ trích xuất cần một mẫu kiểm tra độc lập, trong đó người đánh giá xác nhận danh tính, loại quan hệ, chiều và thời gian khi có. Hiện chưa có kết quả đánh giá đủ để công bố precision hoặc so sánh với một ngưỡng chính xác của đề bài. Số lượng 14 nhãn mô tả độ đa dạng của mô hình dữ liệu, còn mức độ hỗ trợ bằng nguồn cần được đánh giá cho từng loại quan hệ.

== Hướng hoàn thiện

Trước hết, nên bổ sung cho mỗi cạnh mã phiên bản Wikipedia, trường Infobox hoặc câu chứa bằng chứng, thời gian bắt đầu và kết thúc khi nguồn cung cấp. Các quan hệ chuyển nhượng, cho mượn và triệu tập có thể gắn với một sự kiện cụ thể để lưu được cầu thủ, tổ chức và thời điểm liên quan. Sau đó, lấy mẫu theo từng loại quan hệ và gán nhãn độc lập để đo precision, công bố số mẫu và các lỗi thường gặp. Khi có dữ liệu thời gian đủ tốt, có thể tách đồ thị theo mùa giải hoặc nhiệm kỳ để so sánh cấu trúc qua từng giai đoạn.
