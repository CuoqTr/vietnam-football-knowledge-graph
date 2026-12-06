# Chuẩn bị và chia sẻ qua GitHub

## Bản chia sẻ đã lọc

Từ thư mục gốc, chạy:

```powershell
python scripts/export_github.py
```

Lệnh tạo `github-ready/`, giữ cấu trúc và đường dẫn tương đối của mã nguồn. Chỉ đưa nội dung bên trong thư mục này lên kho. Bản gốc và các nguồn Wikipedia cục bộ vẫn được giữ nguyên.

Hai thư mục `football_graph/assignment_network/` và `football_graph/assignment_network_v2/` được loại khỏi bản chia sẻ. Bộ dữ liệu chính là `football_graph/cleaned_2026_11_09/`, cùng mã nhập và kết quả trong `football_graph/clean_neo4j/`.

Script loại thư viện cài sẵn, runtime, database cục bộ, cache/bản chụp nguồn, thông tin cấu hình riêng, log và các bản ZIP/dump trùng. `GITHUB_MANIFEST.json` ghi danh sách tệp, dung lượng và SHA-256 của bản xuất; script kiểm tra checksum sau khi sao chép. Đây không phải chứng nhận chất lượng trích xuất hoặc công cụ phát hiện mọi bí mật.

Để tránh ghi đè bản đang sử dụng, script dừng nếu đích đã tồn tại. Có thể chọn thư mục mới bằng `--output`. Bản xuất gồm mã SLM–GraphRAG, hợp đồng API, prompt, bộ kiểm thử và báo cáo đánh giá.

## Kiểm tra trước khi chia sẻ

1. Đọc `README.md`, `docs/HANDOFF.md`, `docs/DATASETS.md`.
2. Kiểm tra `.gitignore` và danh sách tệp trong manifest.
3. Bàn giao riêng `football_graph/pipeline_data/pages/` nếu người nhận cần tái dựng đúng nguồn; full tests lịch sử còn cần hai snapshot assignment vốn chỉ giữ ở máy gốc.
4. Không tự gán giấy phép cho mã chưa xác định quyền sở hữu; giữ thông tin nguồn Wikipedia trong bằng chứng.

## Khi đã tạo repository

Chưa có repository đích hoặc cấu hình truy cập GitHub trong lần bàn giao này. Sau khi tạo repo, chạy trong `github-ready/` và thay `REPOSITORY_URL` bằng URL thật:

```powershell
git init -b main
git add .
git status --short
git commit -m "Prepare Vietnamese football graph project for collaboration"
git remote add origin REPOSITORY_URL
git push -u origin main
```

Nếu Git yêu cầu xác thực, đăng nhập bằng cơ chế GitHub/Git Credential Manager trên máy của bạn. Không dán token vào tệp mã nguồn hoặc README.

Từ lúc bắt đầu cộng tác, dùng thư mục repo đã push làm nơi phát triển; giữ thư mục gốc làm bản lưu để tránh hai bản mã thay đổi độc lập. Thêm người cùng nhóm trong phần quản lý collaborator của repo và gửi họ liên kết `docs/HANDOFF.md`.

## Kiểm thử sau khi clone

Cài thư viện theo README rồi kiểm tra nhanh:

```powershell
python -m unittest discover -s football_graph -p "test_extraction.py" -v
```

Các tệp `test_assignment_network.py` và `test_expanded_network.py` là kiểm thử lịch sử, cần hai snapshot đã loại. Chỉ chạy toàn bộ sau khi đã khôi phục cả `pipeline_data/pages/`, `assignment_network/` và `assignment_network_v2/` từ máy gốc:

```powershell
python -m unittest discover -s football_graph -p "test_*.py" -v
```

Không bỏ kiểm tra nguồn rồi dùng kết quả còn lại để tuyên bố đã kiểm định đầy đủ bằng chứng.
