# Mạng lưới cầu thủ và huấn luyện viên Việt Nam

Bản này bám theo đề tài: kết hợp lịch sử CLB trong Infobox và văn bản các mục sự nghiệp để xác định quan hệ phát hiện/đào tạo trẻ, chuyển nhượng/cho mượn, triệu tập/trọng dụng. Dùng nguồn Wikipedia EN/VI đã lưu, với URL phiên bản và bằng chứng cho từng cạnh. Đây là bản mạng nghiên cứu ban đầu, chưa phải tập dữ liệu được kiểm định độc lập hoặc phủ hết cầu thủ/HLV Việt Nam.

## Xem và sử dụng mạng

- `coach_player_network.png`: sơ đồ phần mạng có quan hệ trực tiếp HLV → cầu thủ.
- `people_network.graphml`: mở bằng Gephi, chọn đồ thị có hướng; tên hiển thị là thuộc tính `name`. Giữ các người chưa tìm được quan hệ trực tiếp dưới dạng nút cô lập để không che giấu mức độ thiếu dữ liệu.
- `network.graphml`: mạng nhiều loại nút, thêm CLB/đội tuyển làm ngữ cảnh sự nghiệp.
- `people_nodes.csv`, `people_edges.csv`: mạng chỉ gồm người.
- `nodes.csv`, `edges.csv`: toàn bộ mạng có ngữ cảnh.
- `coach_player_context.csv`: đội tuyển/CLB cụ thể, cấp tuổi, năm sự kiện, nhiệm kỳ HLV trong Infobox và trạng thái đối chiếu.
- `movement_events.csv`: một dòng cho mỗi đợt chuyển nhượng/cho mượn; gồm cầu thủ, CLB đi/đến, thời gian, mùa giải, nguồn và trạng thái xác minh.
- `evidence.csv`: nối bằng `edge_id` để tra câu văn hoặc trường Infobox gốc.
- `scope_review.csv`: bằng chứng đưa một người vào nhóm người Việt Nam; những người chưa khớp tiêu chí được giữ trong bảng rà soát.
- `competition_evidence.csv`: đối chiếu hạng đấu theo mùa của các sự kiện đã rà soát.
- `stats.json`: số liệu được tính từ lần chạy mới nhất; không dùng số của bản `release/` thay cho số của mạng này.

## Phạm vi người Việt Nam

Nhóm lõi cần câu giới thiệu trong nguồn mô tả là cầu thủ/HLV Việt Nam hoặc nêu nhập quốc tịch Việt Nam. Không suy từ họ tên, nơi sinh, việc thi đấu V-League hay nhãn hạt giống của crawler. Bộ nhận dạng câu còn dựa trên mẫu từ, có thể bỏ sót; đây không phải cơ sở dữ liệu quốc tịch chính thức. Mô tả nguồn giữa EN/VI có thể mâu thuẫn và cần rà soát, đặc biệt trường hợp nhập tịch.

HLV nước ngoài chỉ được giữ trong lớp người liên quan khi đã có cạnh văn bản trực tiếp đến cầu thủ lõi. Không đưa toàn bộ sự nghiệp nước ngoài của họ vào mạng này. CLB nước ngoài trong sự nghiệp của cầu thủ Việt Nam được giữ làm ngữ cảnh, không tính là người Việt Nam. Khoảng thời gian kế thừa bản release là các giai đoạn giao với 2000–2025; các phát biểu đoạn văn chưa rõ ngày được ghi thời gian trống.

## Định nghĩa cạnh và bằng chứng

| Nhóm | Quan hệ | Điều kiện |
|---|---|---|
| Phát triển cầu thủ | `DISCOVERED_PLAYER` | Nêu đích danh HLV phát hiện cầu thủ; khác với tổ chức tuyển trạch phát hiện |
| Phát triển cầu thủ | `TRAINED_PLAYER` | Nêu trực tiếp HLV đào tạo; muốn gọi là đào tạo trẻ phải có ngữ cảnh đội trẻ |
| Phát triển cầu thủ | `PROMOTED_PLAYER` | Nêu HLV đưa cầu thủ lên đội một; không dùng cho lên U21/U23 |
| Đội tuyển | `CALLED_UP_PLAYER` | Văn bản xác nhận chính HLV triệu tập, giữ riêng cấp tuổi và đội tuyển lớn |
| Đội tuyển | `FAVORED_PLAYER` | Văn bản nói rõ sử dụng/trọng dụng cầu thủ dưới HLV đó; là đánh giá định tính |
| Di chuyển CLB | `TRANSFERRED_TO` | Văn bản xác nhận chuyển đến; không suy từ hai dòng CLB nối tiếp |
| Di chuyển CLB | `LOANED_TO` | Nguồn ghi rõ cho mượn; không gán thành chuyển nhượng lâu dài |

Lịch sử `PLAYED_FOR`, `YOUTH_TRAINED_AT`, `NATIONAL_TEAM_MEMBER` và các vai trò huấn luyện là lớp ngữ cảnh. Thuộc lò đào tạo không chứng minh ai đào tạo; trùng nhiệm kỳ không chứng minh triệu tập/trọng dụng. Không tạo cạnh đồng đội từ tích tất cả cầu thủ cùng CLB.

Hiện có 12 cạnh triệu tập, 3 cạnh đôn lên đội một, 1 cạnh phát hiện và 2 cạnh trọng dụng định tính. Chưa có ví dụ `TRAINED_PLAYER` đủ bằng chứng được xác nhận. Cạnh Mai Đức Chung → Mạc Hồng Quân nói về phát hiện qua tuyển trạch, không biến thành đào tạo trẻ hay trực tiếp triệu tập. Hai cạnh trọng dụng dựa trên một đoạn nguồn về Hoàng Văn Phúc sử dụng luân phiên Nguyễn Thanh Bình và Trần Bửu Ngọc; chưa có số phút/đá chính theo HLV.

`matching_tenure_edge_ids` chỉ xác nhận năm sự kiện giao với khoảng nhiệm kỳ của cùng HLV và đúng đội trong Infobox. Không đồng nghĩa ngày triệu tập nằm trong nhiệm kỳ đã xác minh đến ngày; đầu kết thúc trống vẫn là chưa rõ. Sự kiện không rõ năm giữ năm trống và lưu danh sách nhiệm kỳ như thông tin riêng. Cấp U19 không tự đổi thành U20 vì liên kết chuyển hướng; trường hợp thiếu định danh đúng giữ `team_id` trống.

## Chuyển nhượng giữa các CLB V-League

Phân biệt ba bước: có sự kiện thật; có CLB đi và đến; hai CLB dự V.League 1 ở mùa liên quan. Không dùng hạng đấu hiện tại để hồi suy lịch sử. Hai trường hợp đã đối chiếu danh sách đội theo mùa là Mạc Hồng Quân được cho mượn từ Than Quảng Ninh đến Hải Phòng năm 2020 và Lê Quang Hùng chuyển từ Becamex Bình Dương đến SHB Đà Nẵng trước mùa 2024–25.

Trong cả hai, hành động đến CLB có bằng chứng; CLB đi được tái dựng bằng đối chiếu giai đoạn sự nghiệp Infobox, có trạng thái riêng `assistant_reviewed_infobox_source_spell_not_explicit_from_phrase`. Không trình bày đây là câu văn nguyên bản nói đủ “từ A đến B”. Nguồn mùa giải: [V.League 1 2020](https://en.wikipedia.org/wiki/2020_V.League_1), [V.League 1 2024–25](https://en.wikipedia.org/wiki/2024%E2%80%9325_V.League_1). Bảng quyết định lưu trong `../reviewed_competition_context.json`; trích dẫn mô tả là diễn giải, không phải nguyên văn. Liên kết phiên bản do trang cung cấp được lưu để truy vết; lần kiểm tra web đọc trang thường.

Đà Nẵng dự V.League 2 mùa 2023–24, nên sự kiện tháng 8/2024 được xét cho mùa mới 2024–25. Các sự kiện chưa đối chiếu mùa giữ `needs_event_season_verification`; không được cộng tất cả số sự kiện thành chuyển nhượng giữa hai CLB V.League 1. Các tên CLB hiện tại có thể khác tên lúc diễn ra; các sự kiện đã rà soát có thêm tên tại thời điểm đó.

## Tái tạo và kiểm tra

Tại thư mục `C:\Mạng XH`:

```powershell
python football_graph/build_topic_network.py
python football_graph/render_topic_network.py
python -m unittest discover -s football_graph -p "test_*.py" -v
```

Builder dùng thư viện hiện có của pipeline, chạy từ cache và không tải lại Wikipedia. Vẽ PNG cần Pillow và phông Arial Windows. Không sửa các CSV hoặc mẫu kiểm định cũ của `release/`. Có 24 kiểm thử hồi quy đạt, gồm kiểm tra phạm vi, đầu cạnh, bằng chứng, GraphML, cấp đội tuyển và thời gian. Những kiểm thử này không chứng minh precision/recall; chưa tuyên bố độ chính xác trên 90%. Các quyết định đoạn văn là rà soát bằng trợ lý, cần người đánh giá độc lập đối chiếu nguồn trước khi dùng làm kết quả chính thức.

Nội dung nguồn thuộc các tác giả Wikipedia theo giấy phép ghi trên trang (CC BY-SA); giữ URL, phiên bản, ghi công và điều kiện giấy phép khi chia sẻ.
