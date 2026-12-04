= Kết luận

== Kết quả đạt được

- *Chuẩn hóa và lưu trữ dữ liệu.* Đề tài xây dựng được mạng bóng đá Việt Nam gồm 1.130 nút và 13.380 cạnh thuộc 15 loại quan hệ. Hai tệp CSV sau tiền xử lý được nhập vào Neo4j. Kết quả đối chiếu sau nhập xác nhận mã định danh, đầu mút và loại quan hệ khớp với dữ liệu đã chuẩn hóa.

- *Phân tích cấu trúc mạng.* Khi bỏ qua chiều cạnh, thành phần liên thông lớn nhất gồm 1.109 nút. Độ dài đường đi ngắn nhất trung bình trong thành phần này là 2,71 cạnh. PageRank xếp Becamex Thành phố Hồ Chí Minh ở vị trí cao nhất, trong khi đội tuyển bóng đá quốc gia Việt Nam có độ trung gian cao nhất. Louvain tìm được 28 cộng đồng, gồm 16 nhóm tương ứng với các nút cô lập.

- *Truy vấn và trực quan hóa.* Cơ sở dữ liệu hỗ trợ thống kê theo loại quan hệ và truy vấn đường đi ngắn nhất bằng Cypher. Các chỉ số tính bằng NetworkX được lưu lại trên các nút trong Neo4j. Sơ đồ tương tác cho phép tìm thực thể, xem các nút liền kề và lọc cạnh theo loại quan hệ hoặc trạng thái bằng chứng.

== Hạn chế

- *Mức độ kiểm chứng quan hệ.* Trong 13.380 cạnh, có 2.319 cạnh (17,33%) khớp với hộp thông tin Wikipedia đã lưu. Tỷ lệ này phản ánh phạm vi của bước đối chiếu nguồn. Việc ước lượng độ chính xác của toàn mạng cần một mẫu được kiểm tra độc lập về danh tính, loại quan hệ và chiều cạnh.

- *Thiếu thông tin thời gian và sự kiện.* Nhiều cạnh thiếu mốc thời gian, làm hạn chế việc xác định hai cầu thủ có cùng thi đấu tại một CLB trong một mùa hoặc một cầu thủ có thuộc đội hình trong nhiệm kỳ cụ thể của HLV hay không. Cạnh chuyển nhượng giữa hai CLB còn thiếu mã cầu thủ và thời điểm giao dịch, nên kết quả chỉ mô tả liên kết giữa hai CLB theo chiều đã lưu.

- *Phạm vi diễn giải chỉ số.* Thứ hạng trung tâm và phân hoạch cộng đồng phụ thuộc vào các quan hệ thu thập được và cách biểu diễn đồ thị. Chẳng hạn, các cạnh thi đấu và đào tạo trẻ hướng từ cầu thủ về CLB, góp phần đưa một số CLB lên cao trong bảng PageRank. Khi xét riêng một mùa giải, một loại quan hệ hoặc tập cạnh đã đối chiếu nguồn, cần tính lại chỉ số trên đồ thị tương ứng.
