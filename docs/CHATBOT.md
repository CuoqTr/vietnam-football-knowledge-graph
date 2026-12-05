# Chatbot hỏi đáp đồ thị bóng đá

## Tổng quan

Chatbot là ứng dụng web hỏi đáp bằng văn bản trên bộ dữ liệu Neo4j đã làm sạch. Giao diện không có chức năng hình ảnh. Ứng dụng dùng SLM để phân loại câu hỏi và xác định thực thể; backend tự chọn truy vấn Cypher có sẵn, chỉ đọc. Câu trả lời được dựng từ bản ghi Neo4j trả về thay vì để mô hình tự viết sự kiện, nhằm hạn chế thông tin không có trong đồ thị.

Chatbot truy vấn đúng bộ dữ liệu `vn_football_clean_20261109`, nhãn `VNFootballClean`: hiện có **1.130 nút, 13.380 quan hệ**. Ứng dụng không tự nhập lại dữ liệu; cần chạy Neo4j và nạp bộ dữ liệu này trước.

## Những phần đã làm

- Giao diện chat dạng web, thích ứng màn hình nhỏ; chỉ vùng hội thoại cuộn, không cuộn toàn trang.
- Kết nối Neo4j qua Bolt; trang trạng thái kiểm tra kết nối và số nút của bộ dữ liệu.
- Tích hợp endpoint chat-completions tương thích OpenAI. Mặc định dùng Ollama cục bộ và model `qwen2.5:7b`.
- Chuẩn hóa tìm tên không dấu và một số hậu tố tên CLB như `FC`; nếu có nhiều thực thể trùng tên, người dùng chọn đúng nút trước khi truy vấn tiếp.
- Truy vấn Cypher được tham số hóa, giới hạn theo dataset, thực thi bằng transaction chỉ đọc. Mô hình không được gửi Cypher tùy ý.
- Hiển thị các bộ ba quan hệ, trạng thái bằng chứng và liên kết Wikipedia HTTPS khi có.
- Lịch sử hội thoại chỉ được giữ ở trạng thái trang trong trình duyệt và gửi lại theo yêu cầu; backend không lưu lịch sử lâu dài.

## Loại câu hỏi được hỗ trợ

| Dạng hỏi | Cách truy vấn |
|---|---|
| Thông tin một nút | Tìm cầu thủ, HLV, CLB hoặc đội tuyển |
| Liên kết của một thực thể | Lấy các quan hệ kề một bước |
| Cầu thủ/HLV từng làm gì | Truy vấn sự nghiệp và các quan hệ liên quan |
| Cầu thủ thi đấu/được cho mượn ở đâu | Chỉ lấy `PLAYED_FOR` và `LOANED_TO` |
| Ai từng thi đấu hoặc làm HLV tại một CLB | Truy vấn quan hệ đi vào CLB theo loại quan hệ tương ứng |
| Hai người từng chung CLB nào | Tìm CLB chung qua `PLAYED_FOR`/`LOANED_TO` |
| Hai thực thể nối với nhau ra sao | Tìm đường đi ngắn nhất tối đa 4 quan hệ |

Một số câu hỏi thử:

- `What clubs has Nguyễn Quang Hải played for?`
- `Who coached Hà Nội FC?`
- `Which clubs did two players share?`
- `How are Park Hang-seo and Nguyễn Quang Hải connected?`

Có thể hỏi bằng tiếng Việt hoặc tiếng Anh. Câu chữ tóm tắt hiện dùng mẫu tiếng Anh; tên, loại quan hệ và dữ liệu nguồn được hiển thị theo nội dung trong graph.

## Luồng xử lý

1. Trình duyệt gửi câu hỏi và tối đa 8 lượt gần nhất.
2. SLM trả về JSON gồm loại truy vấn và tên thực thể; backend kiểm tra loại truy vấn nằm trong danh sách cho phép.
3. Backend tìm nút, xử lý trường hợp tên trùng và chạy một truy vấn Cypher cố định với tham số.
4. Câu trả lời ngắn được tạo từ kết quả truy vấn; các thẻ dữ kiện và nguồn được hiển thị riêng bên dưới.

API:

- `GET /` — giao diện chatbot.
- `GET /api/health` — trạng thái Neo4j, mã dataset và số nút/quan hệ.
- `POST /api/chat` — nhận câu hỏi, trả lời, dữ kiện, nguồn và các lựa chọn khi tên bị trùng.

## Cài đặt và chạy trên Windows

Điều kiện: Python 3.11 trở lên; Neo4j đang chạy và đã nạp đúng bộ dữ liệu; Ollama đang chạy nếu dùng model cục bộ.

Từ thư mục gốc repository:

```powershell
.\.venv\Scripts\python.exe -m pip install -r football_graph\chatbot\requirements.txt
ollama pull qwen2.5:7b
```

Ollama phải cung cấp API tại `http://127.0.0.1:11434`. Có thể kiểm tra tên model bằng `ollama list`; đặt đúng tên hiển thị trong `LLM_MODEL`. Mặc định của ứng dụng là:

```powershell
$env:LLM_BASE_URL = "http://127.0.0.1:11434/v1"
$env:LLM_API_KEY = "ollama"
$env:LLM_MODEL = "qwen2.5:7b"
```

Neo4j mặc định là `bolt://127.0.0.1:7687`, database `neo4j`, user `neo4j`. Nếu cần cấu hình khác, đặt biến môi trường trong cùng cửa sổ PowerShell dùng để chạy ứng dụng:

```powershell
$env:NEO4J_URI = "bolt://127.0.0.1:7687"
$env:NEO4J_USER = "neo4j"
$env:NEO4J_DATABASE = "neo4j"
# Chỉ đặt nếu Neo4j bật xác thực:
$env:NEO4J_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'Neo4j password' -AsSecureString)).Password
```

Khởi chạy:

```powershell
.\.venv\Scripts\python.exe -m uvicorn football_graph.chatbot.app:app --host 127.0.0.1 --port 8000
```

Mở <http://127.0.0.1:8000>. Dừng server bằng `Ctrl+C`. Có thể thay Ollama bằng dịch vụ chat-completions tương thích OpenAI qua `LLM_BASE_URL`, `LLM_API_KEY` và `LLM_MODEL`. Nếu dùng dịch vụ hosted, câu hỏi cùng dữ kiện graph được gửi đến nhà cung cấp đó; Ollama giữ suy luận ở máy cục bộ.

## Giới hạn và lưu ý dữ liệu

- Đây là truy vấn đồ thị có luật, chưa phải vector GraphRAG: không có vector index, kho đoạn văn, truy vấn tài liệu hay chức năng hình ảnh.
- Đường đi giới hạn tối đa 4 cạnh; danh sách người tại CLB/HLV giới hạn 40 bản ghi, quan hệ kề giới hạn 50. Giao diện hiển thị tối đa 12 thẻ dữ kiện và 10 liên kết nguồn cho mỗi câu trả lời.
- Không có kết quả chỉ có nghĩa là truy vấn không tìm thấy bản ghi phù hợp trong dataset hiện tại; không chứng minh sự kiện chưa từng xảy ra.
- Dữ liệu có các trạng thái như `needs_evidence`, `needs_identity_review` và `infobox_source_supported`. Trạng thái sau không đồng nghĩa toàn bộ cạnh đã được kiểm định độc lập. Cần mở nguồn và kiểm tra trạng thái trước khi trích dẫn kết luận.
- Chatbot chưa được đánh giá trên bộ câu hỏi chuẩn; chưa có số đo độ chính xác, recall hoặc chất lượng trả lời tổng thể.

## Mã nguồn và kiểm thử

- `football_graph/chatbot/app.py` — API FastAPI và kiểm tra sức khỏe.
- `football_graph/chatbot/llm.py` — client OpenAI-compatible và bộ phân tích ý định.
- `football_graph/chatbot/graph.py` — phân giải tên, truy vấn Neo4j và dựng câu trả lời từ dữ kiện.
- `football_graph/chatbot/static/index.html` — giao diện.
- `football_graph/chatbot/requirements.txt` — thư viện riêng cho chatbot.
- `football_graph/chatbot/README.md` — hướng dẫn chạy ngắn bằng tiếng Anh.
- `football_graph/test_chatbot.py` — kiểm thử bộ phân tích kế hoạch, chuẩn hóa tên, nguồn và mẫu trả lời.

Chạy kiểm thử từ thư mục gốc:

```powershell
.\.venv\Scripts\python.exe -m unittest football_graph.test_chatbot -v
```
