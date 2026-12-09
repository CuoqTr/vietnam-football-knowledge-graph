# Danh mục các phiên bản dữ liệu

Các thư mục dưới đây là những phiên bản khác nhau. Không cộng số lượng hoặc ghép kết quả phân tích giữa chúng mà không chuẩn hóa và đánh giá lại.

| Đường dẫn trong `football_graph/` | Vai trò |
|---|---|
| **`cleaned_2026_11_09/`** | **Bộ chính đã làm sạch, nhập Neo4j và dùng trong báo cáo: 1.130 nút, 13.380 cạnh, 15 loại quan hệ** |
| **`clean_neo4j/`** | **Script nhập/đối chiếu database, số liệu, sơ đồ và báo cáo cho bộ chính; namespace `VNFootballClean`, dataset `vn_football_clean_20261109`** |
| `assignment_network_v2/` | Chỉ giữ trên máy gốc, đã loại khỏi bản GitHub; không phải bộ dùng trong báo cáo Neo4j hiện tại |
| `assignment_network/` | Chỉ giữ trên máy gốc để đối chiếu và phục vụ kiểm thử lịch sử; đã loại khỏi bản GitHub |
| `topic_network/` | Bản bám quan hệ cầu thủ–HLV, có mạng chỉ gồm người và sơ đồ riêng |
| `pipeline_data/output/` | Kết quả pipeline Infobox/NLP cơ sở; phạm vi khác v2, ứng viên NLP chưa tự động thành cạnh đã duyệt |
| `release/` | Một bản xuất đã rà soát; không đồng nghĩa v2 |
| `output/` | Tập sửa TXT thủ công ban đầu |
| `vn_football_nodes.csv`, `vn_football_edges.csv` | Hai CSV đầu vào của `network_analysis/` |
| `network_analysis/` | Kết quả và mã phân tích cho hai CSV ngay trên |
| `new/`, `audit_new/` | Bản dữ liệu khác cùng các kết quả rà soát tương ứng |
| `survey/` | Khảo sát và danh mục ứng viên nguồn |
| `bao_cao_typst/` | Nội dung, hình, PDF; từng phần có thể dùng phiên bản dữ liệu khác nhau, cần đồng bộ trước khi nộp |

## Bộ chính dùng trong báo cáo

- `cleaned_2026_11_09/vn_football_nodes_clean.csv`: 1.130 nút.
- `cleaned_2026_11_09/vn_football_edges_clean.csv`: 13.380 cạnh.
- `clean_neo4j/stats.json`: kết quả phân tích và xác minh sau nhập Neo4j.
- `clean_neo4j/neo4j_csv_comparison.csv`: kết quả so sánh từng node/edge, từng thuộc tính CSV ánh xạ, nhãn node, đầu mút và loại quan hệ với Neo4j. Chạy công cụ chỉ đọc dưới đây để cập nhật:

  ```powershell
  python football_graph\clean_neo4j\compare_clean_neo4j.py --uri bolt://127.0.0.1:7687 --uri bolt://127.0.0.1:7688
  ```

  Mỗi dòng ghi ID, kết quả, trường sai khác cùng JSON phía CSV và Neo4j; các bản ghi thiếu/thừa/trùng cũng được ghi lại. Công cụ không ghi dữ liệu vào Neo4j.
- Có 2.319 cạnh `infobox_source_supported`; chuẩn hóa không đồng nghĩa đã kiểm chứng độ chính xác toàn mạng.
- Các phần báo cáo mới: `chuong-5-neo4j.typ`, `chuong-6-7-neo4j.typ`, `chuong-8-ket-luan.typ` cùng các mục ghi 1.130 nút/13.380 cạnh.
- `bao_cao_typst/ban-xem.typ` hiện vẫn include `chuong-5-7.typ` của bản cũ. Không dùng PDF `chuong-5-7.pdf` để đại diện bộ mới nếu chưa biên dịch lại tài liệu chính.

## Snapshot v2 chỉ còn trên máy gốc

- Nút: **1.506**, trong đó **1.411 người**.
- Cạnh: **5.006**, **14 loại quan hệ**.
- Bản ghi bằng chứng: **7.119**.
- Fingerprint: `a67408113c8eed5d5ef841cea57485b2a87f0ecc9c747fd7cb6105c21085a9ab`.
- Mẫu kiểm định tương ứng: `review_a67408113c8e.csv`.
- Precision: chưa xác định; `submission_ready=false`.

Các số này được đọc từ `assignment_network_v2/stats.json` khi tổ chức bàn giao. Khi thay dữ liệu, cập nhật tài liệu và dùng mẫu đánh giá đúng fingerprint.

## Những gì bàn giao ngoài Git

`pipeline_data/pages/` chứa bản chụp Wikipedia, `pipeline_data/cache/` và `survey/cache/` chứa phản hồi đã tải. Chúng được giữ nguyên trên máy gốc nhưng bị loại khỏi bản GitHub.

Để chạy lại chính xác pipeline, bàn giao riêng bản sao `pipeline_data/pages/` rồi khôi phục đúng đường dẫn. Muốn chạy toàn bộ bộ kiểm thử lịch sử còn cần khôi phục hai thư mục `assignment_network/`, `assignment_network_v2/` từ máy gốc; bản GitHub chỉ hướng dẫn chạy kiểm thử trích xuất độc lập với hai snapshot này. Cache hỗ trợ tiếp tục thu thập nhưng không thay thế bản chụp nguồn. Trước khi chạy lệnh dựng lại, sao lưu các CSV hiện có.

Hai CSV điện ảnh trước đây ở gốc được chuyển vào `archive/legacy_wiki/`; không sử dụng làm đầu vào bóng đá.

## Lấy mẫu phân tầng và đánh giá thủ công

Chạy từ thư mục gốc để lấy mẫu riêng trong từng `node_status` và `evidence_status`. Mặc định dùng mức tin cậy Wilson 95%, sai số mục tiêu ±10% cho mỗi status (97 mẫu/status theo giả định bảo thủ p=0,5); nếu status có ít hơn 97 bản ghi thì lấy toàn bộ. Seed 42 giúp tái lập kết quả:

```powershell
python football_graph\sample_verdict.py
```

Hai CSV mẫu và `verdict_sampling_plan.csv` nằm trong `football_graph/verdict_sample/`. Plan ghi kích thước quần thể, số mẫu, mức tin cậy, sai số và cách lấy mẫu của từng status. Cột `Human_Verdict` để trống để người rà soát điền `0` (sai) hoặc `1` (đúng). Có thể đổi seed hoặc yêu cầu sai số ±5%:

```powershell
python football_graph\sample_verdict.py --margin-of-error 0.05 --seed 20261206
```

Sau khi điền đủ `Human_Verdict` trong cả hai CSV mẫu, tính tỷ lệ đúng và khoảng Wilson 95% riêng cho từng status:

```powershell
python football_graph\score_verdict_sample.py
```
