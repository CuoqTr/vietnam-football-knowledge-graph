# Pipeline Wikipedia → Infobox → NLP → graph ứng viên

Đây là phần triển khai tự động mới, tách khỏi bộ sửa TXT thủ công (`repair_graph.py`) và thư mục điện ảnh. Không dùng 22 cạnh sửa tay để tạo số liệu của pipeline này.

## Phạm vi làm việc

- Nguồn duy nhất: bài Wikipedia tiếng Anh/Việt và metadata do API Wikipedia trả về. Không truy vấn Wikidata, không thu thập bài báo ngoài Wikipedia.
- Hạt giống: các trang cầu thủ nam, HLV và người từng tham gia V.League trong danh mục khảo sát. Loại nhóm chỉ có cầu thủ nữ và nhóm chỉ có CLB khỏi tập người hạt giống. Một số HLV có thể có cả lịch sử huấn luyện nam/nữ; chưa phân loại giới tính toàn bộ nhiệm kỳ.
- Mở rộng một bước tới CLB/đội tuyển/học viện trong lịch sử sự nghiệp và các người được NLP nhắc tới. Không tiếp tục thu thập toàn bộ cầu thủ của CLB nước ngoài. Graph chính chỉ đếm nút thực sự có cạnh Infobox vượt kiểm tra kiểu.
- Khoảng sự kiện mục tiêu 2000–2025: loại khoảng kết thúc trước 2000, bắt đầu sau 2025. Khoảng cắt qua biên giữ nguyên thời gian nguồn. Các dòng không có năm bắt đầu được giữ với `time_status=unknown`; chúng chưa được chứng minh thuộc khoảng mục tiêu. Không diễn giải thời gian trống là còn đang làm việc.
- Bao gồm CLB nước ngoài trong sự nghiệp của người gắn với Việt Nam. `career_context` không đồng nghĩa chắc chắn là CLB nước ngoài: nhãn này chỉ nói thực thể được phát hiện qua sự nghiệp. Chưa có bộ xác minh quốc gia của mọi CLB.

## Các bước đã có code

1. `collect_wikipedia.py`: thu thập trang hạt giống; lưu wikitext, page_id, revision_id, ngày phiên bản và thời điểm lấy dữ liệu. Phân trang, retry/backoff và cache; có thể chạy tiếp sau lỗi mạng.
2. `extract_relations.py`: dùng mwparserfromhell đọc mẫu Infobox, không dùng regex để tách cấu trúc template lồng nhau. Đọc riêng youthclubsN, clubsN, nationalteamN, managerclubsN và cặp trường thời gian. Chỉ nhận đích có đúng một wikilink trong trường; phần chưa xử lý được đi vào issues.
3. NLP luật cho Anh/Việt: chọn mục sự nghiệp, bỏ bảng/thống kê/danh hiệu/đời tư/chú thích, tách câu có bảo vệ liên kết, dùng wikilink làm ứng viên thực thể, phát hiện hành động và vai trò chủ thể–đối tượng. Phủ định, tin đồn, thử việc bị chặn. Luật by/bởi đảo đúng hướng HLV → cầu thủ.
4. `resolve_entities.py`: tải và xác minh trang đích, đi theo redirect và liên kết ngôn ngữ. Không hợp nhất người bằng so khớp tên gần đúng.
5. `build_dataset.py`: kiểm tra kiểu nút, gộp định danh Việt–Anh, gộp các phát biểu trùng cùng nguồn–quan hệ–đích–thời gian; bảo toàn nhiều bằng chứng; loại self-edge, đích thiếu hoặc sai kiểu. Các mốc thời gian khác nhau vẫn là các phát biểu/đợt riêng, chưa tự giải quyết mâu thuẫn giữa nguồn.
6. `evaluate_extraction.py`: chuẩn bị mẫu gán nhãn độc lập và chỉ tính precision khi người đánh giá đã điền nhãn. Không có nhãn thì không tạo kết quả chính xác giả.

## Các quan hệ

Infobox: PLAYED_FOR, LOANED_TO, YOUTH_TRAINED_AT, REPRESENTED_NATIONAL_TEAM, HEAD_COACH_OF, ASSISTANT_COACH_OF, YOUTH_COACH_OF (nếu trường nguồn nêu rõ vai trò).

NLP: JOINED_CLUB, TRANSFERRED_TO, LOANED_TO, RETURNED_TO, CALLED_UP_PLAYER, PROMOTED_PLAYER, DISCOVERED_PLAYER, TRAINED_PLAYER.

JOINED_CLUB chỉ xác nhận gia nhập; RETURNED_TO chỉ xác nhận trở lại, không tự coi là hết cho mượn. TRANSFERRED_TO chỉ nhận từ chuyển đội rõ ràng; chưa tái dựng đầy đủ sự kiện CLB nguồn–đích. Chưa có cạnh TRỌNG_DỤNG vì cần dữ liệu số trận/phút/đá chính dưới từng HLV. TRAINED_PLAYER trong baseline có thể là huấn luyện ở đội một; chưa được coi là đào tạo trẻ nếu thiếu ngữ cảnh.

Đây là danh mục khả năng của luật. Số loại thực có và số loại đã xác minh phải đọc ở dữ liệu/kết quả đánh giá, không đếm số nhãn định nghĩa thành số loại đạt yêu cầu.

## Trạng thái chất lượng

- `automated_accepted_not_gold`: cạnh Infobox vượt kiểm tra kỹ thuật, CHƯA được kiểm chứng độ chính xác >90%.
- `nlp_candidates.csv`: kết quả NLP luôn ở hàng chờ duyệt, không cộng vào graph chính. Phân giải đại từ hiện chỉ là heuristic theo chủ thể trang; có thể nhận sai người trong câu nhiều chủ thể.
- Wikilink là bộ nhận diện/liên kết thực thể ban đầu; tên chỉ viết bằng văn bản chưa có wikilink sẽ bị bỏ sót. Chưa có NER học máy hay mô hình ngôn ngữ được huấn luyện.
- Các Infobox dùng template/tên tham số khác ngoài bộ hỗ trợ, trường nhiều liên kết và vai trò chuyên biệt sẽ được ghi issues thay vì đoán.
- Kiểm thử tổng hợp xác minh hành vi code; không phải tập đánh giá độ chính xác thực tế. Chưa có recall/F1 vì chưa gán nhãn đầy đủ một corpus câu độc lập.

## Chạy

Máy hiện tại đã có thư viện trong `football_graph/vendor`. Với máy khác:

```powershell
python -m pip install -r football_graph/requirements.txt
```

Nếu Python/Windows phải biên dịch C mà không có compiler, có thể dùng bản Python thuần:

```powershell
$env:WITH_EXTENSION='0'
python -m pip install --target football_graph/vendor -r football_graph/requirements.txt
```

Chạy toàn bộ với mạng (cache giúp không tải lại nội dung đã có):

```powershell
python football_graph/pipeline.py --online --language both
```

Tái tạo kết quả từ nguồn đã lưu, không gọi mạng:

```powershell
python football_graph/pipeline.py
```

Mặc định giữ nguồn đã lưu; đây không phải lệnh cập nhật Wikipedia mới nhất. Muốn chạy khảo sát thời điểm mới nên tạo bộ cache/manifest phiên bản riêng, giữ nguyên nguồn và nhãn cũ.

Kiểm thử:

```powershell
python -m unittest discover -s football_graph -p test_extraction.py -v
```

## Tệp đầu ra

Trong `pipeline_data/output/`:

- `nodes.csv`, `edges.csv`: graph tự động từ Infobox sau kiểm tra.
- `evidence.csv`: bằng chứng gắn từng cạnh với trang, phiên bản và trường Infobox.
- `nlp_candidates.csv`: câu văn, quan hệ ứng viên, hai đầu cạnh và lý do chờ duyệt.
- `review_queue.csv`: cả lỗi định danh/kiểu nút, ngoài thời gian và ứng viên NLP.
- `stats.json`: số lượng thực tế và trạng thái từng chỉ tiêu; precision/recall/F1 để null khi chưa đánh giá.
- `manual_audit.json`: mẫu phát biểu để người thứ hai kiểm tra độc lập.

Trong `pipeline_data/`: `pages/` giữ nội dung nguồn; `candidates.json` giữ phát biểu trước lọc; `extraction_issues.json` ghi trường và câu chưa xử lý; `extraction_manifest.json` ghi số phát biểu mỗi trang.

Bằng chứng Infobox được xuất dưới dạng cặp trường thời gian/đội từ nguồn, không khẳng định hai trường vốn nằm liền nhau. Bằng chứng NLP là câu đã bỏ markup/chú thích; wikitext gốc nằm trong pages để đối chiếu. Nguồn được gắn permanent oldid URL. Khi chia sẻ lại nội dung Wikipedia, giữ ghi công và thông tin giấy phép của nguồn.

## Đánh giá và công việc còn lại

Điền correct=true/false và reviewer trong manual_audit.json, kiểm tra cả thực thể, hướng, quan hệ và thời gian. Đây là lấy mẫu đồng đều theo phát biểu bằng chứng, không phải mẫu đồng đều theo cạnh duy nhất. Mẫu Infobox và NLP được báo riêng. Không dùng mẫu này để vừa sửa luật vừa báo kết quả cuối cùng; nếu đã dùng để phát triển phải tạo holdout mới.

```powershell
python football_graph/evaluate_extraction.py score
```

Cần tiếp tục: gán nhãn độc lập; cải thiện phân giải chủ thể và quan hệ HLV–cầu thủ; thêm thông tin đội tuyển/nhiệm kỳ cho triệu tập; ghép sự kiện chuyển nhượng có CLB nguồn–đích; xử lý học viện và đội trẻ chính xác; giải quyết mốc thời gian mâu thuẫn; chứng minh ít nhất 10 loại quan hệ có chất lượng. Chưa nhập Neo4j/chạy thuật toán vì đợt này dừng ở xây dữ liệu và NLP theo yêu cầu.

Tài liệu kỹ thuật: https://www.mediawiki.org/wiki/API:Revisions ; https://mwparserfromhell.readthedocs.io/en/latest/usage.html
