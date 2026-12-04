== Giới thiệu đề tài và thiết kế mạng

Đề tài xây dựng mạng quan hệ bóng đá Việt Nam để mô tả quá trình đào tạo, thi đấu và chuyển đội của cầu thủ, đồng thời biểu diễn vai trò của huấn luyện viên (HLV) tại câu lạc bộ (CLB) và đội tuyển. Mạng được tổ chức dưới dạng đồ thị dị thể (_heterogeneous network_) vì các liên kết có thể nối người với tổ chức, hai người với nhau hoặc hai tổ chức với nhau. Việc lưu loại thực thể và loại quan hệ cho phép phân biệt các liên kết có ý nghĩa khác nhau ngay cả khi chúng nối cùng một cặp nút.

=== Chiến lược lựa chọn nút

- *`Person`* biểu diễn cầu thủ, HLV hoặc người từng đảm nhiệm cả hai vai trò. Hai thuộc tính vai trò trên cùng một nút giúp nối lịch sử thi đấu và huấn luyện của cùng một người.
- *`Club`* biểu diễn CLB xuất hiện trong lịch sử đào tạo trẻ, thi đấu, chuyển nhượng, cho mượn hoặc huấn luyện. Nút CLB cho phép biểu diễn nơi hoạt động và hướng di chuyển giữa các đội.
- *`NationalTeam`* biểu diễn các đội tuyển xuất hiện trong hồ sơ cầu thủ hoặc HLV. Nhóm này giữ ngữ cảnh đội tuyển riêng với CLB, đồng thời phân biệt các cấp đội tuyển khi dữ liệu có định danh riêng.

V.League 1 là điểm xuất phát để khoanh vùng các thực thể gắn với bóng đá Việt Nam. Trang giải đấu trên Wikipedia cung cấp danh sách CLB và các liên kết theo mùa. Trong hồ sơ khảo sát, danh mục cầu thủ V.League cùng các danh mục cầu thủ và HLV liên quan được dùng để xác định các trang hạt giống (_seed_). Từ bài viết của từng người, phạm vi khảo sát được mở rộng qua các liên kết và trường lịch sử đào tạo, thi đấu, đội tuyển và huấn luyện để thu nhận CLB, đội tuyển và những người được nhắc trong ngữ cảnh sự nghiệp. Một CLB ngoài V.League vẫn có thể xuất hiện nếu hồ sơ sự nghiệp có liên hệ với CLB đó. #link("https://vi.wikipedia.org/wiki/Gi%E1%BA%A3i_b%C3%B3ng_%C4%91%C3%A1_V%C3%B4_%C4%91%E1%BB%8Bch_Qu%E1%BB%91c_gia_Vi%E1%BB%87t_Nam")[Trang V.League 1] · #link("https://en.wikipedia.org/wiki/Category:V.League_1_players")[Danh mục cầu thủ V.League 1]

Tệp đầu vào `vn_football_nodes_n.csv` ghi nhận 1.145 nút, gồm 906 cầu thủ, 6 HLV, 108 người có cả hai vai trò, 112 CLB và 13 đội tuyển. Hồ sơ hiện có cho phép xác nhận quy mô của tệp đầu vào và các danh mục dùng khi khảo sát. Việc xác định chính xác nút nào được phát hiện từ mỗi trang hạt giống cần nhật ký truy vết chi tiết hơn.

=== Chiến lược lựa chọn và phân loại cạnh

Ba nhóm quan hệ trong đề bài được cụ thể hóa theo hành động, vai trò của đầu mút và phạm vi hoạt động. Nhóm *đào tạo trẻ* phân biệt nơi đào tạo, việc đôn cầu thủ lên đội một, quan hệ thi đấu, đồng đội và vai trò huấn luyện. Nhóm *chuyển nhượng và cho mượn* phân biệt hai hình thức di chuyển và hai cách biểu diễn, gồm cầu thủ → CLB đích và CLB nguồn → CLB đích. Nhóm *triệu tập và trọng dụng* phân biệt việc cầu thủ có liên hệ với đội tuyển, việc HLV triệu tập cầu thủ và ngữ cảnh trọng dụng ở CLB hoặc đội tuyển. Các quan hệ thi đấu, đồng đội và nhiệm kỳ HLV bổ sung ngữ cảnh để diễn giải ba nhóm chính.

Sau chuẩn hóa, mạng lưu 13.380 cạnh thuộc 15 nhãn Cypher. Với quan hệ đồng đội, thứ tự lưu hai mã nút chỉ phục vụ việc gộp bản ghi đảo chiều. Với các quan hệ có hướng, đầu nguồn và đầu đích được xác định theo vai trò trong từng quan hệ.

#block(breakable: false)[
Cột nguồn trong bảng mô tả bằng chứng dùng để đối chiếu hoặc điều kiện cần kiểm tra cho từng loại cạnh. *Infobox* chỉ hộp thông tin Wikipedia. *Văn bản* chỉ câu hoặc đoạn nêu rõ quan hệ. *Suy diễn theo đội và thời gian* đòi hỏi hai người cùng thuộc một đội trong các khoảng thời gian giao nhau. Trong dữ liệu hiện tại, 2.319 cạnh thuộc sáu loại đã khớp Infobox, còn sáu cạnh `TRANSFERRED_TO` có bằng chứng trích xuất từ văn bản đang chờ rà soát. Các loại suy diễn, chuyển nhượng giữa CLB và trọng dụng vẫn cần đối chiếu theo điều kiện ghi trong bảng.

#figure(
  {
    set text(size: 9pt)
    set par(justify: false, leading: 0.48em)
    table(
      columns: (8mm, 42mm, 24mm, 12mm, 32mm, 1fr),
      align: (center, left, left, center, left, left),
      inset: (x: 3.4pt, y: 4pt),
      stroke: (x: none, y: 0.45pt + rgb("d4dfe6")),
      fill: (_, y) => if y == 0 { rgb("e5eff4") } else if calc.odd(y) { rgb("f7f9fa") },
      table.header([*STT*], [*Nhãn quan hệ (Cypher)*], [*Chiều (nguồn → đích)*], [*Có hướng*], [*Nguồn trích xuất*], [*Ý nghĩa*]),
      [1], [`YOUTH_TRAINED_AT`], [Cầu thủ → CLB], [Có], [Infobox], [Cầu thủ được đào tạo trẻ tại CLB.],
      [2], [`PROMOTED_PLAYER`], [HLV → Cầu thủ], [Có], [Văn bản cần đối chiếu], [HLV đôn cầu thủ lên đội một.],
      [3], [`PLAYED_FOR`], [Cầu thủ → CLB], [Có], [Infobox], [Cầu thủ thi đấu cho CLB.],
      [4], [`TEAMMATE_AT_CLUB`], [Cầu thủ ↔ Cầu thủ], [Không], [Suy diễn cùng CLB và trùng thời gian], [Hai cầu thủ là đồng đội tại CLB.],
      [5], [`HEAD_COACH_OF`], [HLV → CLB / đội tuyển], [Có], [Infobox], [HLV dẫn dắt đội với vai trò HLV trưởng.],
      [6], [`ASSISTANT_COACH_OF`], [HLV → CLB / đội tuyển], [Có], [Infobox], [HLV đảm nhiệm vai trò trợ lý.],
      [7], [`COACHED_PLAYER`], [HLV → Cầu thủ], [Có], [Văn bản hoặc suy diễn cùng đội và trùng thời gian], [Cầu thủ thuộc đội trong nhiệm kỳ của HLV.],
      [8], [`TRANSFERRED_TO`], [Cầu thủ → CLB], [Có], [Văn bản, có ứng viên chờ rà soát], [Cầu thủ chuyển đến CLB.],
      [9], [`TRANSFER_BETWEEN_CLUBS`], [CLB nguồn → CLB đích], [Có], [Văn bản về giao dịch cần đối chiếu], [Liên kết chuyển nhượng từ CLB nguồn đến CLB đích.],
      [10], [`LOANED_TO`], [Cầu thủ → CLB], [Có], [Infobox], [Cầu thủ được cho CLB đích mượn.],
      [11], [`LOAN_BETWEEN_CLUBS`], [CLB cho mượn → CLB nhận mượn], [Có], [Văn bản về giao dịch cần đối chiếu], [Liên kết cho mượn giữa hai CLB.],
      [12], [`NATIONAL_TEAM_AFFILIATION`], [Cầu thủ → Đội tuyển], [Có], [Infobox], [Lịch sử của cầu thủ ghi nhận liên hệ với đội tuyển.],
      [13], [`CALLED_UP_PLAYER`], [HLV → Cầu thủ], [Có], [Văn bản cần đối chiếu], [HLV triệu tập cầu thủ lên đội tuyển.],
      [14], [`FAVORED_IN_NATIONAL_TEAM`], [HLV → Cầu thủ], [Có], [Văn bản hoặc thống kê sử dụng cần đối chiếu], [Cạnh được gán nhãn trọng dụng ở đội tuyển.],
      [15], [`FAVORED_AT_CLUB`], [HLV → Cầu thủ], [Có], [Văn bản hoặc thống kê sử dụng cần đối chiếu], [Cạnh được gán nhãn trọng dụng tại CLB.],
    )
  },
  supplement: [Bảng],
  caption: [Danh mục 15 loại quan hệ trong mạng đã chuẩn hóa. Nguồn dữ liệu `vn_football_edges_clean.csv`.],
) <intro-football-relation-catalog>
]

Để xác nhận một cạnh giữa hai CLB, cần gắn cặp CLB với cầu thủ và giao dịch cụ thể. Với nhãn trọng dụng, cần có tiêu chí về mức độ sử dụng cầu thủ trong nhiệm kỳ, chẳng hạn số trận đá chính hoặc số phút thi đấu. Việc giữ nhãn và trạng thái bằng chứng cho phép truy vấn các bản ghi này trong khi tiếp tục kiểm tra nguồn.
