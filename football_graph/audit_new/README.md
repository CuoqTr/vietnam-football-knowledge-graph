# Đánh giá và sửa bộ node/edge người dùng gửi — 07/11/2026

**Chưa đáp ứng đầy đủ đề tài.** Hai tệp gốc vn_football_nodes.csv và vn_football_edges.csv được giữ nguyên. Đây là bộ sửa của riêng dữ liệu người dùng, không cộng thêm nút/cạnh từ mạng tự động trước đó để làm đủ chỉ tiêu.

## Hai mức dữ liệu cần phân biệt

1. **nodes_normalized.csv + edges_normalized.csv**: bản chuẩn hóa định danh, nhãn và hướng cạnh. Bao gồm cả các cạnh chưa có bằng chứng, phải xem cột status và issues. Không coi toàn bộ bản này là dữ liệu đúng.
2. **nodes_source_supported.csv + edges_source_supported.csv**: tập con có phát biểu Infobox đối chiếu đúng hai thực thể/quan hệ, có kiểm tra kiểu nút và cấp đội tuyển. Đây là tập có nguồn hỗ trợ tự động, chưa phải tập kiểm thử thủ công đạt >90%.

## Kết quả

| Chỉ tiêu | Giá trị |
|---|---:|
| Nút đầu vào | 746 |
| Cạnh đầu vào | 9.603 |
| Bản chuẩn hóa: nút | 716 |
| Bản chuẩn hóa: cạnh khác nhau | 9.477 |
| Nút có cạnh trong bản chuẩn hóa | 689 |
| Nút cô lập | 27 |
| Dòng nút được gộp theo định danh/chuyển hướng Wikipedia | 27 |
| Dòng nút được cách ly | 3 |
| Dòng cạnh cách ly do đầu mút bị loại hoặc tự nối sau gộp | 15 |
| Nút thuộc tập có Infobox hỗ trợ | 644 |
| Cạnh thuộc tập có Infobox hỗ trợ | 2.766 |
| Loại quan hệ trong tập có Infobox hỗ trợ | 6 |
| Nút chưa giải quyết được URL nguồn | 21 |
| Nút còn cần kiểm tra loại thực thể | 10 |

9.603 − 15 − 111 cạnh lặp sau chuẩn hóa = 9.477. Không có ID trùng hoặc đầu cạnh thiếu trong bản xuất. Chưa có kết quả đánh giá độ chính xác. Đối với yêu cầu 2.000 nút, ngay cả bản chuẩn hóa vẫn thiếu 1.284 nút; tập nguồn hỗ trợ còn thiếu 1.356 nút và 2.234 cạnh so với 5.000.

## Đã sửa gì

- Chuẩn hóa các dòng cùng định danh trang Wikipedia và chuyển hướng; bảo toàn ID gốc trong original_ids và node_mapping.csv. Đây là chuẩn hóa theo trang, không phải khẳng định mọi trường hợp lịch sử CLB đã được chuyên gia xác minh. Cần rà các CLB tiền thân/kế nhiệm nếu chung bài Wikipedia nhưng muốn mô hình hóa thành các tổ chức khác nhau.
- Không gộp U19 với U20 hoặc U16 với U17 chỉ vì Wikipedia dùng chung/chuyển hướng bài. Cấp đội tuyển là một phần định danh thể thao.
- Cách ly CLB00043 (URL Hà Tây), CLB00044 (URL Hải Dương): nguồn trả về trang định hướng. Cách ly P00356: URL trang thành viên, không phải bài bách khoa chính. Không suy ra các CLB đó không tồn tại; chỉ loại khai báo nguồn chưa hợp lệ khỏi bản này.
- Tách người → CLB khỏi CLB → CLB cho chuyển nhượng/cho mượn. Các cạnh CLB → CLB thiếu cầu thủ và mã sự kiện vẫn ở hàng chờ.
- Đổi các cạnh đội tuyển → người thành người → REPRESENTED_NATIONAL_TEAM theo nghĩa lịch sử đại diện đội tuyển. Việc đổi nhãn không tự chứng minh cạnh đúng; chỉ những dòng khớp Infobox mới vào tập có nguồn hỗ trợ.
- Đổi nhãn ngược nghĩa “Chịu sự chỉ đạo của HLV” thành COACHED_PLAYER trong hướng người huấn luyện → cầu thủ; chưa xác nhận việc trực tiếp huấn luyện nếu thiếu bằng chứng.
- Chuẩn hóa cặp đồng đội như quan hệ đối xứng để tránh đếm A–B và B–A hai lần.
- Giữ 8 cạnh nghi nhầm Phan Thanh Hưng/Phan Thanh Hùng ở trạng thái cần kiểm tra danh tính; không tự chuyển cạnh sang người khác chỉ vì tên gần giống.
- Bổ sung URL phiên bản Wikipedia, trường/câu bằng chứng, thời gian và phương pháp trích xuất cho những phát biểu đối chiếu được. Không tự điền các thông tin không tìm thấy.

## Bằng chứng và thời gian

`evidence.csv` nối bằng edge_id. Nguồn chủ yếu là các phiên bản Wikipedia đã thu thập ở lượt trước; 45 tiêu đề chưa có nguồn được truy vấn bổ sung trong lượt này. URL oldid giữ đúng phiên bản được đối chiếu, không khẳng định đây là phiên bản mới nhất của mọi bài.

Bằng chứng Infobox gồm cặp trường giai đoạn/đội; không khẳng định hai trường vốn nằm sát nhau trong wikitext. Nếu có nhiều khoảng thời gian, cạnh tổng hợp giữ `time_status=multiple_intervals_see_evidence`, và các khoảng được lưu riêng trong evidence.csv. Không lấy min/max để tạo một giai đoạn thi đấu liên tục giả.

PLAYED_FOR có thể được hỗ trợ bởi dòng cho mượn trong lịch sử thi đấu: cầu thủ thuộc đội nhận mượn trong giai đoạn đó. Không suy ra chuyển nhượng từ các CLB liên tiếp. Nguồn hỗ trợ là dữ liệu Wikipedia, không phải kết luận lịch sử đã được kiểm chứng độc lập.

## Ý nghĩa nhãn chuẩn hóa

| Nhãn | Nghĩa |
|---|---|
| YOUTH_TRAINED_AT | Cầu thủ đào tạo trẻ tại đơn vị |
| PLAYED_FOR | Cầu thủ có lịch sử thi đấu tại CLB |
| LOANED_TO | Cầu thủ được cho CLB mượn |
| REPRESENTED_NATIONAL_TEAM | Cầu thủ đại diện đội tuyển |
| HEAD_COACH_OF | Người dẫn dắt CLB/đội tuyển |
| ASSISTANT_COACH_OF | Người làm trợ lý tại CLB/đội tuyển |
| TRANSFERRED_TO | Cầu thủ chuyển tới CLB; cần văn bản xác nhận |
| TRANSFER_BETWEEN_CLUBS | Luồng chuyển nhượng CLB nguồn → CLB đích, thiếu sự kiện/cầu thủ thì chưa đủ bằng chứng |
| LOAN_BETWEEN_CLUBS | Luồng cho mượn CLB nguồn → CLB đích |
| CALLED_UP_PLAYER | HLV triệu tập cầu thủ |
| PROMOTED_PLAYER | HLV đôn cầu thủ lên đội một |
| COACHED_PLAYER | HLV trực tiếp huấn luyện cầu thủ |
| TEAMMATE_AT_CLUB | Hai người là đồng đội, cần đội và thời gian giao nhau |
| FAVORED_IN_NATIONAL_TEAM | Trọng dụng ở đội tuyển, chưa có tiêu chí đo trong dữ liệu gốc |
| FAVORED_AT_CLUB | Trọng dụng ở CLB, chưa có tiêu chí đo trong dữ liệu gốc |

15 nhãn sau tách nghĩa không đồng nghĩa đã đạt 15 loại quan hệ đúng. Tập có nguồn hỗ trợ hiện chỉ có 6 loại.

## Các tệp kiểm tra

- edges_need_review.csv: những cạnh chưa được đưa vào tập có Infobox hỗ trợ.
- node_issues.csv, quarantined_edges.csv: phần bị cách ly, không xóa khỏi bản gốc.
- node_mapping.csv, change_log.csv: ánh xạ về ID gốc.
- source_checks.csv: đối chiếu URL/trang/phiên bản.
- audit_summary.json: số liệu do code tính lại.

Chạy lại: `python football_graph/audit_user_graph.py`. Script dùng dữ liệu nguồn Wikipedia đã lưu trong pipeline_data; không tự tải lại mọi bài hoặc mở rộng mạng. Việc còn lại là bổ sung bằng chứng và gán nhãn độc lập cho cạnh NLP/suy luận, xác minh danh tính và mở rộng số thực thể thật. Không nên nộp bộ này với tuyên bố đã đạt đầy đủ chỉ tiêu.
