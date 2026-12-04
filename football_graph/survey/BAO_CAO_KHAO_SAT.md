# Khảo sát khả năng đạt 2.000 nút cho mạng bóng đá Việt Nam

Ngày khảo sát: 06/11/2026. Nguồn duy nhất: Wikipedia tiếng Anh và tiếng Việt. Đây là khảo sát nguồn và số ứng viên, chưa phải dữ liệu graph đã xác minh.

## Kết luận để quyết định phạm vi

Chưa đủ căn cứ cam kết đạt 2.000 nút hợp lệ nếu chỉ dùng trang riêng của cầu thủ/HLV Việt Nam và CLB tại Việt Nam. Phạm vi mở rộng thêm người nước ngoài từng thi đấu/huấn luyện tại Việt Nam có triển vọng hơn nhưng danh mục khảo sát hiện vẫn dưới 2.000. Phương án bao gồm toàn bộ lịch sử CLB trong và ngoài Việt Nam của những người này đáng khảo sát tiếp; không tự động thay đổi phạm vi đề tài.

Không thể kết luận toàn bộ Wikipedia có tối đa 1.653 thực thể. Các thể loại con chưa duyệt hết; người chỉ xuất hiện trong đội hình/danh sách, học viện và đội tuyển chưa được kiểm kê đầy đủ. Ngược lại, số ứng viên cũng có thể giảm sau kiểm tra thực thể và gộp tên CLB lịch sử.

## Phương pháp

- Đọc 22 tên thể loại trực tiếp qua MediaWiki API, xử lý toàn bộ phân trang categorymembers. Hai tên thể loại giải đấu tiếng Việt trả về 0: đây chỉ là kết quả của tên đã truy vấn, không chứng minh không có cầu thủ giải đấu đó.
- Chỉ nhận bài ở namespace 0; thể loại và hình ảnh không được tính là nút.
- Đọc chuyển hướng, cờ định hướng và liên kết ngôn ngữ Việt–Anh. Gộp theo liên kết, không tự gộp theo chuỗi tên. Không truy vấn Wikidata.
- Loại 6 trang danh sách/định hướng theo tiêu chí đã ghi trong code. Việc lọc loại bài chưa phải xác minh toàn bộ nội dung.
- Lưu phản hồi API trong cache, danh mục URL/page_id và kết quả gộp để truy vết.

## Kết quả sau gộp

| Chỉ tiêu | Số lượng |
|---|---:|
| Trang tiếng Anh trong danh mục, trước gộp liên ngôn ngữ | 1.468 |
| Trang tiếng Việt trong danh mục, trước gộp liên ngôn ngữ | 979 |
| Tổng trang theo ngôn ngữ | 2.447 |
| Trang danh sách/định hướng bị loại | 6 |
| Ứng viên sau xử lý chuyển hướng và liên kết ngôn ngữ | **1.653** |
| Ứng viên người, gồm cả người nước ngoài | **1.558** |
| Ứng viên CLB | **95** |
| Trong nhóm người: cầu thủ/HLV Việt Nam | **855** |
| Khoảng thiếu so với 2.000, ngay ở mức ứng viên | **347** |

Các nhóm dưới đây chồng lấn, KHÔNG cộng để tính tổng:

| Nhóm phát hiện | Ứng viên sau gộp trong nhóm |
|---|---:|
| Cầu thủ nam Việt Nam, gồm nhóm lịch sử đã chọn | 710 |
| Cầu thủ nữ Việt Nam | 123 |
| HLV Việt Nam | 107 |
| Cầu thủ nước ngoài ở Việt Nam | 652 |
| HLV nước ngoài ở Việt Nam | 85 |
| Nhóm cầu thủ V.League 1/2 đã chọn | 982 |
| CLB | 95 |

Ví dụ nguồn: [Cầu thủ nam Việt Nam](https://en.wikipedia.org/wiki/Category:Vietnamese_men%27s_footballers), [Ngoại binh ở Việt Nam](https://en.wikipedia.org/wiki/Category:Expatriate_men%27s_footballers_in_Vietnam), [HLV Việt Nam](https://en.wikipedia.org/wiki/Category:Vietnamese_football_managers), [CLB Việt Nam](https://en.wikipedia.org/wiki/Category:Football_clubs_in_Vietnam). Số chính xác trong khảo sát lấy từ API đã lưu; trang được máy tìm kiếm lưu đệm có thể hiển thị số cũ.

## Bổ sung từ danh sách ngoại binh

Đọc [List of foreign footballers in Vietnam](https://en.wikipedia.org/w/index.php?title=List_of_foreign_footballers_in_Vietnam&oldid=1383614106), các dòng gạch đầu dòng theo quốc gia có tên cầu thủ, CLB và thời gian:

- 616 dòng ứng viên, 616 khóa tên/liên kết thô khác nhau.
- 392 thực thể đã khớp với danh mục thể loại.
- 171 tên không có liên kết bài riêng.
- 53 đích liên kết chưa khớp danh mục (có thể là redirect, tên khác, liên kết đỏ hoặc người mới).

Không cộng 616 vào 1.653. Còn tối đa 224 khóa thô cần định danh từ phần danh sách đã xử lý; chúng chưa được chứng minh là 224 người mới. Bảng người nhập tịch ở đầu trang được bỏ qua để tránh đếm tên khai sinh/tên Việt hai lần; vì vậy đây chưa phải kiểm kê đầy đủ mọi phần của trang.

Người không có trang riêng vẫn có thể là nút nếu một bài Wikipedia khác mô tả rõ danh tính và quan hệ. Điều kiện là có ID do nhóm quản lý, ngữ cảnh đủ phân biệt, nguồn và bằng chứng; không bắt buộc mỗi nút phải có một trang tiểu sử riêng.

## Mẫu lịch sử CLB và khả năng có cạnh

Lấy ngẫu nhiên có thể tái lập 30 trang trong nhóm ngoại binh tiếng Anh, seed 20261106. Chỉ đếm trường clubsN trong wikitext, không đếm youthclubsN, nationalteamN hoặc manageryearsN.

- 235 dòng lịch sử CLB đội một, trung bình 7,83 dòng/người.
- Bộ dò nhận được trường clubsN trên 25/30 trang; 5 trang không nhận được trường này cần kiểm tra định dạng/nội dung, không được hiểu là cầu thủ không có lịch sử CLB. Trung bình trên dùng cả 30 trang, chỉ là thống kê của bộ dò mẫu.
- 189 đích liên kết CLB khác nhau theo tên bài thô.
- Bao gồm CLB trên toàn thế giới, không giới hạn V.League.
- Đây là dòng Infobox/đích liên kết ứng viên, chưa phải 235 cạnh và 189 nút hợp lệ: cần gộp redirect/CLB đổi tên, kiểm tra loại đội và các lần trở lại.

Kết quả mẫu cho thấy mở rộng theo toàn bộ sự nghiệp có thể bổ sung nhiều CLB và quan hệ có ý nghĩa. Không nhân 7,83 với toàn bộ người để tuyên bố đã đạt 5.000 cạnh; chưa khảo sát cạnh toàn bộ quần thể và còn sai khác giữa người trong nước/ngoại binh, CLB trong nước/ngoài nước.

Với 1.558 ứng viên người, 5.000 cạnh tương ứng khoảng 3,21 cạnh/người nếu toàn bộ cạnh đều đi từ người. Đây chỉ là mức cần đạt để lập kế hoạch, không phải số cạnh đã đo. Nếu chỉ tính cạnh trong bóng đá Việt Nam, không được dùng lịch sử CLB nước ngoài để chứng minh đủ cạnh.

## Đề xuất bước tiếp theo

1. Giữ đề tài nhưng diễn đạt phạm vi rõ: những người gắn với bóng đá Việt Nam; quyết định có cho phép các CLB nước ngoài trong lịch sử sự nghiệp của họ hay không.
2. Nếu chỉ chấp nhận thực thể trong nước: duyệt tiếp các thể loại con, trang đội hình lịch sử, danh sách cầu thủ, đội tuyển nam/nữ/trẻ và học viện; định danh 224 khóa chưa khớp trước khi hứa đạt 2.000.
3. Nếu cho phép toàn bộ lịch sử sự nghiệp: kiểm kê các CLB từ Infobox của toàn bộ danh mục, giải quyết chuyển hướng và thực thể lịch sử, rồi đếm lại. Không cần mở rộng sang cầu thủ không có liên hệ với Việt Nam.
4. Chỉ sau khi xác nhận đủ nguồn mới chạy trích xuất quy mô lớn và lưu graph. Ít nhất 10 loại quan hệ có bằng chứng và độ chính xác trên 90% là các điều kiện độc lập, chưa được kiểm chứng bằng khảo sát số trang này.

## Tệp truy vết và chạy lại

- `category_counts.csv`: số bài trực tiếp và thể loại con ở từng nguồn.
- `article_inventory.csv`: 2.447 trang, nhóm phát hiện và entity_key sau gộp.
- `summary.json`: thống kê sau gộp.
- `foreign_list_entries.csv`, `list_summary.json`: ứng viên từ danh sách ngoại binh.
- `career_sample.csv`, `career_sample_summary.json`: mẫu lịch sử CLB và mã phiên bản nguồn.
- `cache/`: phản hồi API đã dùng, phục vụ tái lập lần khảo sát này.

Chạy từ C:\Mạng XH (cần kết nối mạng cho các truy vấn chưa có cache):

```powershell
python football_graph/survey_scale.py
python football_graph/survey_lists.py
python football_graph/survey_career_sample.py
```

Mặc định script dùng cache, không phải cập nhật số lượng theo thời gian thực ở mỗi lần chạy. Muốn khảo sát một ngày khác cần lưu một thư mục khảo sát mới hoặc quản lý phiên bản cache riêng.
