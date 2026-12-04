# Bộ dữ liệu bóng đá Việt Nam — bản sửa

## Kết luận

Đạt ngưỡng số lượng: **4.361 nút, 9.568 cạnh duy nhất, 10 loại quan hệ**. Chỉ sử dụng nguồn Wikipedia tiếng Anh/Việt. **Chưa chứng minh đạt độ chính xác trên 90%**, chưa coi đây là bản đã hoàn thành toàn bộ yêu cầu bài tập.

Đây là bản mở rộng từ kho Wikipedia của pipeline, không chỉ xóa trùng hai CSV người dùng gửi. Hai CSV gốc ở thư mục cha được giữ nguyên. Số lượng chỉ tính nút tham gia cạnh được giữ lại.

## Phạm vi cần ghi trong báo cáo

Mạng cầu thủ và HLV có liên hệ với bóng đá Việt Nam, gồm người Việt Nam, ngoại binh và HLV nước ngoài; kèm các CLB/đội tuyển trong lịch sử sự nghiệp của họ, kể cả ngoài Việt Nam. Giữ khoảng thời gian có năm bắt đầu xác định và giao với giai đoạn 2000–2025; giữ nguyên thời gian nguồn, không cắt ngày kết thúc về 2025. Đây không phải ảnh chụp dữ liệu tại cuối năm 2025.

Có 1.328 Person, 2.992 Club và 41 NationalTeam. **4.361 nút không đồng nghĩa 4.361 cầu thủ/HLV Việt Nam.** Nếu giảng viên yêu cầu 2.000 nút đều là người Việt hoặc chỉ CLB V-League, bản này chưa đáp ứng phạm vi đó. Đội trẻ/đội dự bị có trang nhận diện riêng có thể là nút Club; không gộp các cấp đội tuyển vì dùng chung trang Wikipedia.

## Các quan hệ

| Loại | Chiều và ý nghĩa | Số cạnh |
|---|---|---:|
| PLAYED_FOR | Person → Club: có trong lịch sử thi đấu cấp CLB | 7.216 |
| LOANED_TO | Person → Club: được cho mượn đến CLB | 1.052 |
| HEAD_COACH_OF | Person → đội: HLV trưởng | 174 |
| NATIONAL_TEAM_MEMBER | Person → NationalTeam: ghi ở lịch sử đội tuyển | 606 |
| ASSISTANT_COACH_OF | Person → đội: trợ lý HLV | 48 |
| YOUTH_TRAINED_AT | Person → Club: được đào tạo trẻ tại CLB | 449 |
| YOUTH_COACH_OF | Person → Club: HLV đào tạo trẻ | 1 |
| CALLED_UP_PLAYER | HLV → cầu thủ: câu văn nêu đích danh HLV triệu tập | 10 |
| PROMOTED_PLAYER | HLV → cầu thủ: câu văn nêu đích danh HLV đôn lên đội một | 3 |
| TRANSFERRED_TO | Cầu thủ → CLB đích: văn bản nêu chuyển đến CLB | 9 |

NATIONAL_TEAM_MEMBER không khẳng định đã ra sân hay được một HLV cụ thể triệu tập. YOUTH_TRAINED_AT không tự suy ra ai phát hiện cầu thủ. Không suy ra chuyển nhượng chỉ từ hai dòng CLB liên tiếp. TRANSFERRED_TO hiện là quan hệ đến CLB đích; **chưa biểu diễn đầy đủ sự kiện CLB đi → CLB đến**. Những câu chỉ nói “chuyển đến” chưa chứng minh có phí chuyển nhượng.

Ba loại quan hệ NLP có 22 cạnh được đối chiếu câu nguồn bằng trợ lý; 11 ứng viên sai được ghi lý do loại trong `nlp_review_log.json`. Các loại ít cạnh còn rất mỏng. Chưa có loại “trọng dụng” hay “phát hiện” được kiểm chứng đủ tin cậy; không tạo chúng chỉ để tăng số loại.

## Đã sửa

- Gộp theo bộ ba (source_id, relation, target_id); các mùa/khoảng thời gian khác nhau được giữ trong `periods`, không nhân số cạnh.
- Loại cạnh không có thời gian xác định hoặc ngoài phạm vi; giữ danh sách lý do trong `excluded_records.csv`.
- Loại trường hợp caption đội B/II/Uxx trỏ vào đội mẹ; tách các cạnh nghi gộp CLB Công an TPHCM lịch sử/hiện tại.
- Tách các lỗi và trường hợp chưa rõ trong mẫu kiểm tra khỏi bản dùng chính, gồm CLB sai thời kỳ và khoảng thời gian EN/VI mâu thuẫn.
- Giữ bằng chứng theo phiên bản Wikipedia (`oldid`), không chỉ URL trang hiện tại.
- Không thêm nút giả, cạnh đồng đội theo tích Descartes, hoặc suy đoán HLV từng làm việc cùng thời gian là người triệu tập.

Quy tắc lọc bảo thủ có thể loại cả trường hợp đúng; chúng nằm trong hàng chờ để phục hồi sau khi xác minh. Chuyển hướng/langlink Wikipedia vẫn có thể gây nhầm thực thể ở các trường hợp chưa được kiểm tra; sửa các lỗi đã thấy không chứng minh toàn bộ dữ liệu đúng.

## Kiểm định

`validation.json`: không trùng ID/bộ ba, không cạnh thiếu đầu mút, không self-loop; 9.568/9.568 cạnh có bằng chứng Wikipedia; 19 kiểm thử hồi quy đạt. Đây là kiểm tra kỹ thuật, **không phải accuracy**.

`edge_audit_100.json` là mẫu ngẫu nhiên cố định của **bản trước lần sửa cuối**: trợ lý đối chiếu trích đoạn, đánh giá 81 phù hợp nguồn, 3 sai, 16 chưa chắc. Tỷ lệ phù hợp bảo thủ là 81%, không phải kết quả đạt 90%. Không dùng lại mẫu đã phục vụ sửa lỗi để tuyên bố độ chính xác bản cuối. Đối chiếu trích đoạn cũng không tương đương xác minh độc lập toàn bài hay sự thật ngoài Wikipedia.

`independent_audit_200.csv` là mẫu mới chưa gán nhãn, loại các cạnh từng có trong mẫu 100. Hai thành viên mở bằng chứng tương ứng trong `edge_evidence.csv` và trang oldid, kiểm tra thực thể, chiều cạnh, loại quan hệ, thời gian, phạm vi. Ghi correct=1 khi tất cả đúng; correct=0 khi sai; trường hợp chưa quyết định để trống và ghi lý do. Điền reviewer. Không điền hàng loạt dựa trên việc chương trình chạy thành công.

Chạy `python football_graph/score_release_audit.py` sau khi hoàn tất. Chỉ báo cáo precision trên mẫu được đánh giá, kèm khoảng tin cậy Wilson 95%; không gọi đây là recall. Để chứng minh chất lượng từng loại quan hệ, cần kiểm tra bổ sung có phân tầng, đặc biệt kiểm tra toàn bộ 22 cạnh NLP và loại YOUTH_COACH_OF chỉ có một cạnh. Mẫu ngẫu nhiên tổng thể dễ bị PLAYED_FOR chi phối.

## Tệp và cách dùng

- `vn_football_nodes.csv`: id, name, type, nguồn và phạm vi.
- `vn_football_edges.csv`: id, hai đầu mút, relation, periods, methods và nguồn bản ghi.
- `edge_evidence.csv`: nối với cạnh bằng edge_id, gồm câu/Infobox, section, URL oldid và phương pháp.
- `stats.json`: thống kê bản hiện tại; precision=null có nghĩa chưa đo độc lập.
- `import_neo4j.cypher`: sao chép ba CSV vào thư mục import của Neo4j, chạy các câu lệnh trong Neo4j Browser. Dùng nhãn FootballEntity cộng Person/Club/NationalTeam. Lệnh nhập giữ URL bằng chứng trên quan hệ; trích đoạn đầy đủ lưu trong CSV để tra cứu bằng ID. Script này **chưa chạy trên máy chủ Neo4j**, không coi việc đã sinh script là đã lưu graph vào CSDL.

Tái tạo CSV bằng `python football_graph/release_graph.py`; các quyết định nguồn nằm trong `reviewed_nlp_release.json` và `release_review_exclusions.json` ở thư mục cha. Mẫu kiểm định hiện gắn với bản này; thay đổi tập cạnh thì phải đóng băng phiên bản và tạo mẫu mới, không âm thầm ghi đè nhãn cũ.

## Việc còn lại để nộp bài

1. Chốt với giảng viên phạm vi mở rộng và cách tính nút gồm Person/Club/NationalTeam.
2. Hoàn tất kiểm định độc lập; nếu chưa đạt, sửa quy tắc chung và đánh giá trên mẫu chưa dùng để sửa.
3. Bổ sung CLB đi/đến, đội tuyển và ngữ cảnh thời kỳ HLV cho các sự kiện NLP; chỉ thêm “phát hiện/trọng dụng” khi có bằng chứng rõ và định nghĩa nhất quán.
4. Nhập và kiểm tra số lượng trong Neo4j; thực hiện thuật toán theo yêu cầu cuối kỳ.
5. Viết báo cáo tối thiểu 10 trang, phân công hai người, thống kê, giới hạn, và đưa mã nguồn lên GitHub. Các bước này chưa được đánh dấu hoàn thành chỉ vì CSV đủ số lượng.
