# Hợp đồng hỏi đáp v1.0

Giao diện `POST /api/v1/ask` dùng JSON UTF-8 và hiện chạy cho mẫu câu cầu thủ từng thi đấu cho cả hai CLB. Hợp đồng dùng JSON Schema Draft 2020-12. Chọn `$defs/request` cho request, `$defs/response` cho HTTP 200 và `$defs/error` cho lỗi HTTP. Ba tệp mẫu ghi `mock: true` ở ngoài payload. Frontend có thể dùng trực tiếp trường `response` của mỗi tệp để dựng giao diện.

| Mock | Cách hiển thị |
|---|---|
| [Có đáp án](examples/answered.json) | Trả lời về Vũ Văn Quyết, vẽ đường đi 2-hop và mở hai trích đoạn Infobox của cùng phiên bản Wikipedia |
| [Cần làm rõ](examples/needs_clarification.json) | Hiển thị lời hỏi lại và hai ứng viên Nguyễn Quang Hải |
| [Thiếu bằng chứng](examples/insufficient_evidence.json) | Hiển thị thông báo theo phạm vi dữ liệu và giữ nguyên năm được hỏi |

`question` là trường bắt buộc, dài tối đa 1.000 ký tự và có ít nhất một ký tự ngoài khoảng trắng. Mặc định `max_hops=3`, `top_k=8`, `year=null` và `evidence_policy=source_supported`. Dịch vụ sẽ áp dụng các mặc định khi đọc request vì trình xác thực JSON Schema chỉ kiểm tra dữ liệu. `top_k` giới hạn số đường đi trả về, từ 1 đến 20. Nếu giới hạn làm mất kết quả, `scope.truncated=true` và `scope.completeness=partial`. Chỉ dùng `complete_in_scope` nếu đã duyệt đầy đủ phạm vi được mô tả.

`edges[].source` và `edges[].target` lưu hướng nghiệp vụ của cạnh. Vẽ mũi tên theo hai trường đó khi `directed=true`. Đọc `paths[].node_ids` theo thứ tự duyệt và dùng `steps[].traversal` để biết mỗi cạnh được đi xuôi hay ngược. `start_year` hoặc `end_year` bằng `null` biểu thị năm chưa xác định.

Tra `claims[].source_ids` và `edges[].source_ids` trong `sources`. Hiển thị `sources[].text` dưới dạng văn bản và dẫn ra `url` của phiên bản nguồn. Trường `kind=infobox` có thể chứa wikitext của các trường Infobox. Hai mục bằng chứng có thể cùng URL và khác `chunk_id`. ID nút/cạnh là ID nghiệp vụ trong dataset của response. ID path, claim và source dùng để tham chiếu trong mỗi phản hồi.

Các lỗi HTTP dùng cùng `request_id` để tra log. Payload chứa `error.code` và `error.message`.

| HTTP | Mã lỗi |
|---|---|
| 422 | `invalid_request` |
| 503 | `upstream_unavailable` |
| 504 | `upstream_timeout` |
| 500 | `internal_error` |

Chế độ thử nghiệm dựng đường đi từ hai cạnh `PLAYED_FOR` có liên kết đến trường Infobox đã đối chiếu. Các giới hạn cho câu hỏi 1–3 hop nằm trong hợp đồng để mở rộng sau. Kiểm tra hợp đồng và endpoint bằng `python -m unittest discover -s tests -v`.
