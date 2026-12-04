== Tiền xử lý dữ liệu

Dữ liệu đầu vào gồm `vn_football_nodes_n.csv` với 1.145 nút và `vn_football_edges_n.csv` với 13.427 dòng cạnh. Mỗi dòng trong bảng cạnh tham chiếu đến hai thực thể trong bảng nút bằng mã định danh. Quy trình tiền xử lý chuẩn hóa bảng nút trước, sau đó dùng ánh xạ mã định danh để cập nhật bảng cạnh. Hai tệp kết quả được kiểm tra trước khi nhập vào Neo4j.

=== Chuẩn hóa thực thể

Tên hiển thị được chuẩn hóa về dạng Unicode NFC và loại khoảng trắng thừa. URL được làm sạch khoảng trắng ở hai đầu. Loại thực thể được thống nhất thành `Person`, `Club` hoặc `NationalTeam`. Hai thuộc tính `has_player_role` và `has_coach_role` cho phép lưu cả hai vai trò trên cùng một nút người.

Khi có đủ căn cứ để xác định hai dòng biểu diễn cùng một thực thể, một mã được chọn làm mã đại diện, còn các mã gốc được giữ trong `original_node_ids`. Chẳng hạn, bản ghi `CLB00100` (SHB Đà Nẵng) được ánh xạ về `CLB00029` (Đà Nẵng). Bảy dòng bí danh được gộp theo cách này. Các trường hợp cùng trỏ đến một trang Wikipedia nhưng danh tính hoặc lịch sử đổi tên còn chưa rõ được giữ riêng để rà soát. Ngoài ra, 8 nút bị loại do nội dung không phù hợp với loại thực thể hoặc trang nguồn không phù hợp.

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
    [Tách `CALLED_UP_PLAYER` (HLV → cầu thủ) khỏi `NATIONAL_TEAM_AFFILIATION` (cầu thủ → đội tuyển).],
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
