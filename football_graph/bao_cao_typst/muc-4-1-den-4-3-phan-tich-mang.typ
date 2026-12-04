// Đặt sau đoạn mở đầu Phần 4. Thay Mục 4.1–4.2 cũ bằng tệp này.
#let football-analysis-table(columns, ..cells) = table(
  columns: columns,
  align: (x, _) => if x == 0 { left + horizon } else { center + horizon },
  inset: (x: 5pt, y: 4pt),
  stroke: (x: none, y: 0.45pt + rgb("d4dfe6")),
  fill: (_, y) => if y == 0 { rgb("e5eff4") } else if calc.odd(y) { rgb("f7f9fa") },
  ..cells,
)

== Thống kê, phân tích các nút

Trong 1.013 nút người, có 1.008 người mang vai trò cầu thủ và 113 người mang vai trò HLV. Hai nhóm giao nhau ở 108 nút. Có 997 nút người tham gia ít nhất một quan hệ. Cả 16 nút cô lập đều chỉ mang vai trò cầu thủ.

Trong mục này, *bậc theo số cạnh* là số bản ghi quan hệ gắn với một nút, tính cả cạnh đi vào và cạnh đi ra. Các quan hệ khác loại giữa cùng hai thực thể vẫn được đếm riêng. Mỗi cạnh vô hướng đóng góp một đơn vị bậc cho mỗi đầu mút.

#figure(
  football-analysis-table(
    (1.1fr, 1fr, 1fr),
    table.header([*Khoảng bậc*], [*Số nút*], [*Tỷ lệ*]),
    [0], [16], [1,42%],
    [1], [66], [5,84%],
    [2–4], [99], [8,76%],
    [5–9], [261], [23,10%],
    [10–19], [258], [22,83%],
    [20–49], [341], [30,18%],
    [50–99], [45], [3,98%],
    [≥ 100], [44], [3,89%],
    [*Tổng*], [*1.130*], [*100,00%*],
  ),
  supplement: [Bảng],
  caption: [Phân bố bậc theo số cạnh gắn với mỗi nút.],
) <football-analysis-degree-bins>

Bậc trung bình là *23,68*. Theo phương pháp hạng gần nhất, các phân vị $P_50$, $P_90$, $P_95$ và $P_99$ lần lượt bằng *14, 44, 81 và 190*. Bậc lớn nhất là *315*. Có 44 nút đạt bậc từ 100 trở lên, gồm 26 cá nhân, 15 CLB và 3 đội tuyển.

Trong nhóm CLB, bậc trung bình là 39,13 và trung vị là 7. Chênh lệch này phản ánh sự tập trung quan hệ ở một số CLB lớn. Trong nhóm người, bậc trung bình của các nút có cả hai vai trò là 62,61, so với 16,53 ở nhóm chỉ có vai trò cầu thủ và 41,60 ở nhóm chỉ có vai trò HLV. Nhóm chỉ có vai trò HLV gồm 5 nút.

#figure(
  football-analysis-table(
    (auto, 1.1fr, 0.65fr, 1.1fr, 0.75fr),
    table.header([*Hạng*], [*Câu lạc bộ*], [*Bậc*], [*Huấn luyện viên*], [*Số cầu thủ*]),
    [1], [Hà Nội], [234], [Trương Việt Hoàng], [157],
    [2], [Thanh Hóa], [191], [Hoàng Văn Phúc], [151],
    [3], [Viettel], [190], [Phan Thanh Hùng], [140],
    [4], [Becamex TP.HCM], [187], [Lê Huỳnh Đức], [139],
    [5], [Sài Gòn], [182], [Nguyễn Hữu Thắng], [137],
  ),
  supplement: [Bảng],
  caption: [Năm CLB có nhiều cạnh nhất và năm HLV kết nối nhiều cầu thủ nhất qua quan hệ `COACHED_PLAYER`.],
) <football-analysis-ranks-by-role>

Số cầu thủ ở bảng trên đếm đầu mút đích khác nhau của riêng quan hệ `COACHED_PLAYER`. Quan hệ này nối 70 HLV với 708 cầu thủ. Xét thêm `CALLED_UP_PLAYER`, `FAVORED_IN_NATIONAL_TEAM` và `PROMOTED_PLAYER`, tổng phạm vi tăng lên 79 HLV và 820 cầu thủ.

== Thống kê, phân tích các cạnh

Trong 13.380 quan hệ lưu trữ, có 9.698 cạnh có hướng (72,48%) và 3.682 cạnh đồng đội vô hướng (27,52%). Cạnh người–người chiếm tỷ lệ lớn nhất với 9.240 cạnh (69,06%), tiếp theo là CLB–người (2.532), đội tuyển–người (839) và CLB–CLB (769).

Khi bỏ hướng, 13.380 cạnh quy về 11.669 cặp nút, trong đó 1.427 cặp (12,23%) mang nhiều loại quan hệ. Hai tổ hợp xuất hiện nhiều nhất là triệu tập cùng trọng dụng ở đội tuyển (517 cặp) và thi đấu cùng đào tạo trẻ tại CLB (278 cặp). Khi chỉ xét cạnh có hướng và gộp theo cặp nguồn–đích, có 344 trên 8.174 cặp có cặp đảo chiều (4,21%). Xét riêng từng nhãn, `TRANSFER_BETWEEN_CLUBS` có 274 trên 598 cạnh có chiều ngược lại cùng nhãn và `LOAN_BETWEEN_CLUBS` có 30 trên 171 cạnh.

#figure(
  text(size: 9pt)[#football-analysis-table(
    (2.9fr, auto, auto, auto, auto, auto, auto),
    table.header([*Loại quan hệ*], [*Số cạnh*], [*Tỷ lệ*], [*IB*], [*BE*], [*DT*], [*Khác*]),
    [`TEAMMATE_AT_CLUB`], [3.682], [27,52%], [0,00%], [95,98%], [4,02%], [0,00%],
    [`COACHED_PLAYER`], [3.266], [24,41%], [0,00%], [99,20%], [0,80%], [0,00%],
    [`PLAYED_FOR`], [1.483], [11,08%], [66,42%], [5,33%], [28,25%], [0,00%],
    [`FAVORED_IN_NATIONAL_TEAM`], [1.275], [9,53%], [0,00%], [99,92%], [0,08%], [0,00%],
    [`CALLED_UP_PLAYER`], [832], [6,22%], [0,00%], [99,16%], [0,84%], [0,00%],
    [`NATIONAL_TEAM_AFFILIATION`], [782], [5,84%], [91,94%], [4,09%], [0,90%], [3,07%],
    [`TRANSFER_BETWEEN_CLUBS`], [598], [4,47%], [0,00%], [48,66%], [51,34%], [0,00%],
    [`YOUTH_TRAINED_AT`], [364], [2,72%], [80,22%], [6,32%], [13,46%], [0,00%],
    [`LOANED_TO`], [260], [1,94%], [58,08%], [9,23%], [32,69%], [0,00%],
    [`HEAD_COACH_OF`], [220], [1,64%], [61,36%], [17,73%], [20,91%], [0,00%],
    [`TRANSFERRED_TO`], [214], [1,60%], [0,00%], [68,69%], [28,50%], [2,80%],
    [`PROMOTED_PLAYER`], [184], [1,38%], [0,00%], [100,00%], [0,00%], [0,00%],
    [`LOAN_BETWEEN_CLUBS`], [171], [1,28%], [0,00%], [50,88%], [49,12%], [0,00%],
    [`ASSISTANT_COACH_OF`], [48], [0,36%], [77,08%], [4,17%], [18,75%], [0,00%],
    [`FAVORED_AT_CLUB`], [1], [0,01%], [0,00%], [100,00%], [0,00%], [0,00%],
    [*Tổng*], [*13.380*], [*100,00%*], [*17,33%*], [*73,11%*], [*9,33%*], [*0,22%*],
  )],
  supplement: [Bảng],
  caption: [Phân bố 15 loại quan hệ và trạng thái bằng chứng theo từng loại.],
) <football-analysis-relation-evidence>

Cột *Tỷ lệ* dùng tổng số cạnh của toàn mạng làm mẫu số. Bốn cột trạng thái dùng số cạnh của từng loại làm mẫu số. *IB* tương ứng `infobox_source_supported`, *BE* tương ứng `needs_evidence` và *DT* tương ứng `needs_identity_review`. Cột *Khác* gồm 24 cạnh `source_evidence_needs_review` và 6 cạnh `nlp_evidence_needs_review`. Các tỷ lệ được làm tròn độc lập.

Hai quan hệ đồng đội và huấn luyện cầu thủ chiếm 51,93% tổng số cạnh, nhưng phần lớn các bản ghi thuộc hai nhóm này vẫn cần bổ sung bằng chứng. Tỷ lệ khớp Infobox cao nhất thuộc về liên hệ với đội tuyển (91,94%) và đào tạo trẻ tại CLB (80,22%). Toàn mạng có 2.377 cạnh kèm URL bằng chứng. Trạng thái khớp Infobox ghi nhận kết quả đối chiếu với nguồn Wikipedia đã lưu.

Thông tin thời gian gồm 2.187 cạnh có một khoảng thời gian nguồn (16,35%), 137 cạnh có nhiều khoảng cần tra trong bằng chứng (1,02%) và 11.056 cạnh có trạng thái chưa xác định (82,63%). Trong các mốc bắt đầu đã ghi, giai đoạn 2010–2019 có 971 cạnh và giai đoạn 2020–2026 có 751 cạnh. Các số liệu này mô tả phần dữ liệu có mốc thời gian.

== Phân tích cấu trúc liên thông, độ đo trung tâm và cộng đồng

=== Tính liên thông và đường đi ngắn nhất

Đồ thị đơn vô hướng gồm 1.130 nút và 11.669 cặp nút duy nhất. Khi bỏ hướng và gộp các cạnh cùng cặp đầu mút, mạng có 19 thành phần liên thông. Thành phần lớn nhất gồm *1.109 nút* (*98,14%*), hai thành phần nhỏ có 3 và 2 nút, và 16 thành phần còn lại là các nút cô lập. Trong thành phần lớn nhất, đường đi ngắn nhất giữa hai nút dài trung bình *2,71 cạnh*. Đường kính bằng 7 cạnh.

Để đánh giá đặc điểm thế giới nhỏ, nhóm đối chiếu thành phần lớn nhất với 5 đồ thị ngẫu nhiên $G(n,m)$ có cùng 1.109 nút và 11.665 cạnh (seed 42–46). Hệ số phân cụm trung bình của thành phần lớn nhất là *0,289*, trong khi mức trung bình của các đồ thị đối chiếu là *0,019*. Độ dài đường đi ngắn nhất trung bình của hai bên lần lượt là *2,71* và *2,64* cạnh. Với đối chứng cùng quy mô và số cạnh, sự kết hợp giữa mức phân cụm cao hơn và đường đi có độ dài gần nhau cho thấy dấu hiệu của cấu trúc thế giới nhỏ trong mạng đã xây dựng. #link("https://doi.org/10.1038/30918")[Watts và Strogatz (1998).]

=== Các độ đo trung tâm

Degree Centrality trên đồ thị đơn vô hướng bằng số hàng xóm duy nhất của nút chia cho 1.129. Betweenness Centrality cũng được tính trên đồ thị này bằng phương pháp chuẩn hóa của NetworkX. Chỉ số đo mức độ nút nằm trên đường đi ngắn nhất giữa các cặp nút khác. PageRank dùng đồ thị có hướng với hệ số suy giảm $alpha = 0.85$. Mỗi quan hệ đồng đội đóng góp hai cung ngược chiều và các cung trùng hướng được gộp.

#figure(
  football-analysis-table(
    (auto, 1fr, 1fr, 1fr),
    table.header([*Hạng*], [*Degree Centrality*], [*PageRank*], [*Betweenness*]),
    [1], [ĐTQG Việt Nam \
      0,2436], [Becamex TP.HCM \
      0,02051], [ĐTQG Việt Nam \
      0,0787],
    [2], [Hoàng Văn Phúc \
      0,2241], [Sài Gòn \
      0,01823], [Hoàng Văn Phúc \
      0,0598],
    [3], [ĐTQG U-23 Việt Nam \
      0,2232], [Hà Nội \
      0,01786], [Park Hang-seo \
      0,0512],
    [4], [Nguyễn Hữu Thắng \
      0,1957], [Thanh Hóa \
      0,01581], [ĐTQG U-23 Việt Nam \
      0,0486],
    [5], [Park Hang-seo \
      0,1771], [Đà Nẵng \
      0,01532], [Nguyễn Hữu Thắng \
      0,0475],
  ),
  supplement: [Bảng],
  caption: [Năm nút có điểm cao nhất theo từng độ đo trung tâm. Nguồn dữ liệu `node_metrics.csv`.],
) <football-analysis-centrality>

Đội tuyển Việt Nam có 275 hàng xóm duy nhất và đứng đầu về cả Degree Centrality lẫn Betweenness. Điểm Betweenness của đội tuyển Việt Nam, đội U-23 và các HLV Hoàng Văn Phúc, Park Hang-seo, Nguyễn Hữu Thắng cho thấy các nút này thường nằm trên những đường ngắn nối các nhóm thực thể. Kết quả phụ thuộc vào các cạnh hiện có trong mạng, trong đó nhiều quan hệ giữa HLV và cầu thủ còn cần đối chiếu nguồn.

Cả năm nút dẫn đầu PageRank đều là CLB. Các cạnh `PLAYED_FOR` và `YOUTH_TRAINED_AT` dẫn từ cầu thủ về CLB, góp phần truyền điểm về các nút tổ chức. Chẳng hạn, Becamex TP.HCM nhận 80 bản ghi thi đấu và 3 bản ghi đào tạo trẻ. Điểm của CLB còn phụ thuộc vào các loại cạnh đến khác và mức đóng góp của từng nút nguồn. Các số đếm theo loại quan hệ được lấy trước khi gộp các cung cùng hướng.

=== Phát hiện cộng đồng bằng thuật toán Louvain

Louvain chạy trên đồ thị đơn vô hướng, không trọng số, với seed 42. Thuật toán chia mạng thành *28 cộng đồng* với modularity *0,335*. Trong đó, 16 nhóm đơn nút tương ứng với 16 nút cô lập. Trong 12 cộng đồng có từ hai nút trở lên, 10 cộng đồng nằm trong thành phần liên thông lớn nhất, còn hai cộng đồng có 2 và 3 nút là hai thành phần liên thông nhỏ.

- *Cộng đồng 1 (202 nút).* Gồm đội tuyển Việt Nam và các HLV Park Hang-seo, Toshiya Miura, Henrique Calisto. Các cạnh nội nhóm nổi bật gồm trọng dụng ở đội tuyển (299 cạnh) và triệu tập (153 cạnh), cho thấy nhóm tập hợp liên kết đội tuyển qua nhiều giai đoạn.
- *Cộng đồng 2 (141 nút).* Gồm Becamex TP.HCM, Gia Lai, Đồng Nai, Đồng Tháp và HLV Nguyễn Hữu Thắng. Hai loại cạnh nội nhóm nhiều nhất là đồng đội (286 cạnh) và huấn luyện cầu thủ (209 cạnh). Thành phần này ghi nhận nhiều liên kết CLB ở phía Nam và Tây Nguyên, đồng thời có đội tuyển U-19 Việt Nam.
- *Cộng đồng 4 (137 nút).* Gồm đội tuyển U-23 Việt Nam, HLV Kim Sang-sik và CLB Công an Hà Nội. Có 79 cạnh liên hệ với đội tuyển bên trong nhóm, cùng các quan hệ đồng đội và huấn luyện cầu thủ.
- *Cộng đồng 7 (86 nút).* Gồm CLB Hà Nội, các HLV Hoàng Văn Phúc, Lê Đức Tuấn, Đinh Thế Nam, Chu Đình Nghiêm và các cầu thủ Đỗ Hùng Dũng, Đỗ Duy Mạnh. Hai loại quan hệ nội nhóm nhiều nhất là huấn luyện cầu thủ (210 cạnh) và đồng đội (196 cạnh).

Số cạnh nội nhóm trên đây lấy từ các bản ghi quan hệ trong CSV có hai đầu mút cùng cộng đồng. Thành viên và loại cạnh nội nhóm được dùng để mô tả phân hoạch của mạng tổng hợp qua nhiều năm.

