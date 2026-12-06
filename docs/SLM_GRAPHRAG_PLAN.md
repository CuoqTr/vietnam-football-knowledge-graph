# Kế hoạch đề xuất triển khai nhánh SLM–GraphRAG

> Dự án: Đồ thị tri thức và mạng lưới bóng đá Việt Nam.\
> Nhánh thực hiện: `feature/slm-graphrag`.\
> Nhánh tích hợp: `feature/chatbot-multihop`.\
> Ngày lập tài liệu: **05/12/2026**, múi giờ Asia/Bangkok.\
> Trạng thái: **Kế hoạch triển khai; các chức năng mới mô tả dưới đây chưa được xây dựng hoặc nghiệm thu.**

Tài liệu cung cấp bối cảnh, dữ liệu nền, các quyết định đã chốt, kiến trúc đề xuất, công việc theo giai đoạn, giao diện tích hợp và tiêu chí đánh giá. Người nhận có thể dùng tài liệu này để bắt đầu làm việc mà không cần đọc lại lịch sử trao đổi.

## 1. Tóm tắt định hướng

Nhánh SLM–GraphRAG xây dựng phần xử lý văn bản và hỏi đáp có căn cứ trên đồ thị bóng đá đã chuẩn hóa. Hướng triển khai là giữ nguyên dữ liệu nền, bổ sung lớp tài liệu/bằng chứng, sử dụng SLM không quá 9 tỷ tham số và truy xuất các đường đi 2–3 hop trước khi tạo câu trả lời.

Sản phẩm bàn giao của nhánh là dịch vụ Python và hợp đồng dữ liệu cho phép nhánh chatbot lấy được:

- Câu trả lời tiếng Việt.
- Thực thể đã xác định và các trường hợp cần làm rõ.
- Đoạn bằng chứng cùng URL và phiên bản nguồn.
- Các node, cạnh và đường đi thực sự được sử dụng để trả lời.
- Thông tin phạm vi, độ đầy đủ và thời gian xử lý.

**Mốc đầu tiên:** một câu hỏi 2-hop chạy xuyên suốt từ câu hỏi đến đường đi, hai bằng chứng và đáp án có dẫn nguồn. Sau đó mới mở rộng số loại câu hỏi, dữ liệu và giao diện.

## 2. Bối cảnh bài cuối kỳ

### 2.1. Yêu cầu được cung cấp

| Nhóm yêu cầu | Thành phần | Điểm |
|---|---|---:|
| Làm giàu và phân tích dữ liệu | Thu thập, lựa chọn tập văn bản làm giàu | 0,5 |
| | Nhận dạng thực thể liên quan chủ đề | 0,5 |
| | Nhận dạng quan hệ giữa thực thể | 0,5 |
| | Phương án đánh giá chất lượng đồ thị | 0,5 |
| Phân tích mạng xã hội | Khoảng cách ngắn nhất trung bình, kiểm tra thế giới nhỏ | 0,5 |
| | Xếp hạng node, ví dụ PageRank | 0,5 |
| | Phát hiện cộng đồng và hạt nhân | 0,5 |
| Ứng dụng đồ thị tri thức | Chọn mô hình ngôn ngữ không quá 9 tỷ tham số cho phân tích/xử lý dữ liệu | 1,0 |
| | Biểu diễn đồ thị tri thức và áp dụng RAG, ưu tiên GraphRAG | 0,5 |
| | Chatbot sử dụng suy luận Multi-hop và biểu diễn đồ thị | 3,0 |

Bảng phản ánh phần đề bài đã được cung cấp, không khẳng định đây là toàn bộ thang điểm môn học.

### 2.2. Trách nhiệm của nhánh này

Nhánh SLM–GraphRAG trực tiếp thực hiện phần lựa chọn/sử dụng SLM, xử lý văn bản, làm giàu có kiểm soát, truy xuất đồ thị, tạo đáp án và đánh giá các thành phần này. Kết quả hỗ trợ phần NER, trích xuất quan hệ, đánh giá đồ thị và ứng dụng Multi-hop.

Phần giao diện chat và vẽ đồ thị thuộc nhánh chatbot. Phần phân tích mạng đã có kết quả nền; nếu thay phiên bản dữ liệu hoặc thêm cạnh vào mạng dùng để báo cáo, phải chạy lại phép phân tích tương ứng.

## 3. Repository và cách cộng tác

- Repository: [CuoqTr/vietnam-football-knowledge-graph](https://github.com/CuoqTr/vietnam-football-knowledge-graph).
- Nhánh gốc: `main`.
- Hai nhánh phụ đã được tạo và đẩy lên GitHub: `feature/slm-graphrag`, `feature/chatbot-multihop`.
- Thư mục làm việc Git trên máy bàn giao: `C:\Mạng XH\github-ready`.
- Thư mục nguồn/lưu trữ trước khi chuẩn bị GitHub: `C:\Mạng XH`.
- Sau khi cộng tác, phát triển trong repo đã clone; tránh sửa song song hai bản rồi sao chép đè không kiểm soát.
- Việc thêm collaborator vào GitHub không tự cấp quyền truy cập Neo4j.

Tại thời điểm soạn tài liệu, bản làm việc đang ở `main`. Việc xuất tài liệu không đồng nghĩa đã checkout nhánh chức năng, commit, push hoặc triển khai các tính năng được đề xuất.

Các commit riêng trên hai nhánh không tự thay đổi nhau. Khi merge có thể có conflict nếu sửa cùng một đoạn, hoặc lỗi tích hợp do thay đổi hợp đồng API dù Git gộp được. Commit công việc trước khi chuyển nhánh và thống nhất hợp đồng dữ liệu trước khi viết hai phía.

## 4. Quyết định dữ liệu đã chốt

### 4.1. Bộ dữ liệu chính

Dùng hai tệp sau làm baseline duy nhất của phần ứng dụng và phần báo cáo Neo4j hiện tại:

- [vn_football_nodes_clean.csv](../football_graph/cleaned_2026_11_09/vn_football_nodes_clean.csv).
- [vn_football_edges_clean.csv](../football_graph/cleaned_2026_11_09/vn_football_edges_clean.csv).

| Thành phần | Số lượng |
|---|---:|
| Node | 1.130 |
| Person | 1.013 |
| Club | 104 |
| NationalTeam | 13 |
| Cạnh | 13.380 |
| Loại quan hệ | 15 |

Person là một định danh người, có thể mang vai trò cầu thủ, HLV hoặc cả hai. Không cộng số vai trò để suy ra số người.

Checksum SHA-256 tại thời điểm lập kế hoạch:

```text
vn_football_nodes_clean.csv
29da203a0057ade68954b07bde6a1e902a6db00796f6f643d122e6ee7fcbc773

vn_football_edges_clean.csv
9e92bac37227edda4575233836af95b61f0d8ca77cb2dd02f789e9e9501f57b5
```

Lưu checksum vào manifest của mỗi lượt thực nghiệm. Nếu dữ liệu thay đổi, tạo phiên bản mới và ghi rõ ảnh hưởng đến kết quả; không tiếp tục dùng số liệu baseline như kết quả của mạng mới.

### 4.2. Neo4j và kết quả hiện có

- Script nhập/đối chiếu và phân tích: [clean_neo4j/analyze_clean.py](../football_graph/clean_neo4j/analyze_clean.py).
- Nhãn nền: `VNFootballClean`.
- Thuộc tính dataset nền: `vn_football_clean_20261109`.
- Script thêm các nhãn vai trò/kiểu như `Person`, `Player`, `Coach`, `Club`, `NationalTeam` khi thích hợp.
- [stats.json](../football_graph/clean_neo4j/stats.json) lưu kết quả lịch sử của Neo4j Community 5.26.0 ở chế độ embedded, với `verified_against_csv=true`.
- Các phép PageRank, Louvain, k-core và centrality chạy bằng NetworkX; không mô tả chúng là thuật toán đã chạy bằng Neo4j GDS.
- [node_metrics.csv](../football_graph/clean_neo4j/node_metrics.csv), [sơ đồ HTML](../football_graph/clean_neo4j/vn_football_network.html), [BAO_CAO.md](../football_graph/clean_neo4j/BAO_CAO.md) là kết quả của bộ chính.

Các bản ghi xác minh trên mô tả lượt chạy lịch sử. Chúng không chứng minh database đang chạy hoặc đã được triển khai trên Aura ở máy nhận.

Các chỉ số nền để đối chiếu với phần báo cáo:

| Chỉ số của toàn mạng chuẩn hóa/phép chiếu đã ghi nhận | Giá trị |
|---|---:|
| Thành phần liên thông khi bỏ hướng | 19 |
| Node trong thành phần lớn nhất | 1.109 |
| Node cô lập | 16 |
| Khoảng cách trung bình trong thành phần lớn nhất | Khoảng 2,713 |
| Đường kính thành phần lớn nhất | 7 |
| Hệ số phân cụm trung bình | Khoảng 0,286 |
| Cộng đồng Louvain | 28 |
| Modularity | Khoảng 0,335 |
| K-core lớn nhất | 19 |

Khoảng cách ngắn riêng lẻ chưa đủ kết luận mạng thế giới nhỏ; phần báo cáo vẫn cần đối chiếu độ phân cụm và mạng ngẫu nhiên phù hợp. Khi chỉ giữ 2.319 cạnh có hỗ trợ Infobox, thống kê hiện có ghi 626 node có cạnh, chia thành hai thành phần với thành phần lớn nhất 624 node. Vì vậy, phạm vi trả lời có bằng chứng hẹp hơn toàn mạng 1.130 node; phải đo độ bao phủ này thay vì mặc định mọi câu hỏi đều trả lời được.

### 4.3. Các phiên bản cần phân biệt

| Thư mục | Ý nghĩa |
|---|---|
| `cleaned_2026_11_09/` | Bộ chính đã chuẩn hóa, dùng tiếp cho kế hoạch này |
| `clean_neo4j/` | Mã nhập và kết quả phân tích của bộ chính |
| `network_analysis/` | Mã/kết quả phân tích cũ dùng hai CSV gốc khác |
| `pipeline_data/output/` | Kết quả pipeline Infobox/NLP cơ sở, không đồng nhất với bộ chính |
| `topic_network/`, `release/`, `output/`, `audit_new/`, `new/` | Các lượt dựng/rà soát lịch sử còn giữ để đối chiếu |
| `archive/legacy_wiki/` | Hai CSV điện ảnh cũ, không thuộc dữ liệu bóng đá |
| `assignment_network/` | Bản khác: 697 node, 2.707 cạnh; chỉ còn ở máy gốc |
| `assignment_network_v2/` | Bản khác: 1.506 node, 5.006 cạnh; chỉ còn ở máy gốc |

Người dùng đã yêu cầu bỏ cả hai thư mục assignment khỏi bản đưa lên GitHub. Không khôi phục chúng làm dữ liệu chính của nhánh này. Những mã cạnh giống nhau giữa các phiên bản không đủ để kết luận là cùng một phát biểu.

### 4.4. Báo cáo tương ứng

Các phần dùng bộ chính gồm:

- [chuong-5-neo4j.typ](../football_graph/bao_cao_typst/chuong-5-neo4j.typ).
- [chuong-6-7-neo4j.typ](../football_graph/bao_cao_typst/chuong-6-7-neo4j.typ).
- [chuong-8-ket-luan.typ](../football_graph/bao_cao_typst/chuong-8-ket-luan.typ).
- Các mục giới thiệu, tiền xử lý và phân tích ghi 1.130 node/13.380 cạnh.

`bao_cao_typst/ban-xem.typ` hiện vẫn include `chuong-5-7.typ` của bản cũ. Không dùng PDF cùng tên như báo cáo của bộ mới nếu chưa chỉnh tài liệu chính và biên dịch lại.

## 5. Schema baseline và chất lượng bằng chứng

### 5.1. Cột dữ liệu

Node:

```text
Id, Label, entity_type, has_player_role, has_coach_role,
Wikipedia_URL, node_status, original_node_ids, is_isolated
```

Cạnh:

```text
Id, Source, Target, Type, relation, original_relation,
original_edge_ids, evidence_status, review_reason, evidence_url,
start_time, end_time, time_status
```

Tên cột CSV phân biệt với các thuộc tính đã ánh xạ trong Neo4j: ví dụ `Id` thành `id`, `Label` thành `name`. Bộ đọc phải kiểm tra schema, ID trùng và đầu cạnh, không đổi tên tệp để tráo một phiên bản dữ liệu khác.

### 5.2. Trạng thái bằng chứng hiện tại

| `evidence_status` | Cạnh | Chính sách đề xuất |
|---|---:|---|
| `infobox_source_supported` | 2.319 | Đối tượng ưu tiên cho pilot; cần gắn lại bằng chứng và đánh giá độc lập |
| `needs_evidence` | 9.782 | Chưa dùng làm căn cứ khẳng định nếu chưa bổ sung bằng chứng |
| `needs_identity_review` | 1.249 | Giải quyết danh tính trước khi sử dụng |
| `source_evidence_needs_review` | 24 | Rà soát bằng chứng nguồn |
| `nlp_evidence_needs_review` | 6 | Rà soát bằng chứng NLP |
| Tổng | 13.380 | Không đồng nghĩa 13.380 sự thật đã được xác minh |

`infobox_source_supported` là trạng thái đối chiếu nguồn tự động, không phải nhãn gold hoặc chứng nhận precision. Một URL hợp lệ cũng không tự chứng minh mọi quan hệ giữa hai thực thể.

### 5.3. Số cạnh theo quan hệ

| Quan hệ | Tổng cạnh | Cạnh `infobox_source_supported` |
|---|---:|---:|
| `YOUTH_TRAINED_AT` | 364 | 292 |
| `PLAYED_FOR` | 1.483 | 985 |
| `NATIONAL_TEAM_AFFILIATION` | 782 | 719 |
| `HEAD_COACH_OF` | 220 | 135 |
| `LOANED_TO` | 260 | 151 |
| `ASSISTANT_COACH_OF` | 48 | 37 |
| `TRANSFER_BETWEEN_CLUBS` | 598 | 0 |
| `LOAN_BETWEEN_CLUBS` | 171 | 0 |
| `TRANSFERRED_TO` | 214 | 0 |
| `CALLED_UP_PLAYER` | 832 | 0 |
| `FAVORED_IN_NATIONAL_TEAM` | 1.275 | 0 |
| `FAVORED_AT_CLUB` | 1 | 0 |
| `PROMOTED_PLAYER` | 184 | 0 |
| `COACHED_PLAYER` | 3.266 | 0 |
| `TEAMMATE_AT_CLUB` | 3.682 | 0 |

Số 0 ở cột cuối chỉ có nghĩa chưa có cạnh mang trạng thái đó trong snapshot, không phải kết luận lịch sử rằng các quan hệ này không tồn tại. Pilot ưu tiên sáu loại đầu; các quan hệ HLV–cầu thủ trực tiếp cần bổ sung nguồn trước khi dùng để chứng minh chất lượng ứng dụng.

### 5.4. Nguyên tắc ngữ nghĩa

1. Cùng CLB không đủ để suy ra HLV trực tiếp đào tạo, phát hiện hoặc triệu tập cầu thủ.
2. Hai giai đoạn sự nghiệp liền nhau không đủ để xác định một vụ chuyển nhượng có CLB nguồn/đích.
3. Không gộp cấp tuổi đội tuyển hoặc người gần giống tên khi chưa giải quyết định danh.
4. Thời gian trống là chưa biết, không có nghĩa đang còn thi đấu/làm việc.
5. Cạnh `TEAMMATE_AT_CLUB` là đối xứng; hướng lưu ID không phải hướng ngữ nghĩa.
6. Câu hỏi danh sách đầy đủ cần truy vấn đầy đủ theo phạm vi; top-k tìm kiếm không chứng minh tính đầy đủ.
7. Không tìm được đáp án trong corpus phải trả thiếu dữ liệu, không chuyển thành kết luận phủ định ngoài thực tế.

## 6. Nguồn văn bản và khả năng tái lập

### 6.1. Nguồn hiện có và còn thiếu trong GitHub

Nguồn hiện tại là Wikipedia tiếng Việt/Anh. Tại máy gốc, bản chụp được lưu trong `football_graph/pipeline_data/pages/`; thư mục này không nằm trong bản GitHub. `pipeline_data/cache/`, `survey/cache/`, thư viện cài sẵn, runtime và database cục bộ cũng đã bị loại.

CSV sạch giữ trạng thái và URL bằng chứng nhưng không chứa đầy đủ các đoạn văn cần thiết cho RAG. Công việc đầu nhánh phải khôi phục hoặc thu thập corpus có phiên bản, thay vì chỉ embedding tên node hay mô tả do mô hình tự viết.

### 6.2. Thứ tự chuẩn bị nguồn

1. Kiểm tra bản chụp cục bộ có đúng trang và revision mà `evidence_url` tham chiếu hay không.
2. Bàn giao riêng bản chụp cần dùng và khôi phục đúng đường dẫn; không coi mọi trang trong cache đều tự động thuộc bộ chính.
3. Nếu thiếu revision, thu thập có kiểm soát theo `oldid` trong URL bằng chứng.
4. Với cạnh chưa có bằng chứng, tìm tài liệu theo hai thực thể và quan hệ; ghi rõ đây là bước bổ sung mới.
5. Trang mới nhất phải được lưu như phiên bản nguồn mới; không giả định nó giống revision dùng trong baseline.

Mỗi tài liệu cần có `document_id`, tiêu đề, ngôn ngữ, URL, Wikipedia page/revision ID khi có, thời điểm lấy, SHA-256 nội dung, thông tin nguồn/giấy phép và phiên bản bộ xử lý.

### 6.3. Chia đoạn và xử lý Infobox

- Giữ tiêu đề mục và quan hệ đoạn–tài liệu; loại menu, quảng cáo hoặc phần không liên quan.
- Khởi đầu với khoảng 250–350 token theo tokenizer embedding, overlap khoảng 40–60 token; điều chỉnh trên tập phát triển.
- Tính cả tiêu đề và tiền tố vào giới hạn đầu vào embedding; không cắt âm thầm dữ liệu vượt giới hạn.
- Tách riêng nội dung sự nghiệp, đội tuyển và huấn luyện khi phù hợp.
- Với Infobox, giữ cặp trường–giá trị, thời gian, wikilink và vị trí trong nguồn; không bịa câu văn rồi ghi là trích dẫn nguyên văn.
- Lưu văn bản nguồn và văn bản đã chuẩn hóa riêng. Nếu dùng offset sau chuẩn hóa, ghi rõ offset thuộc văn bản nào.
- ID đoạn ổn định phải gắn với tài liệu, revision và phiên bản chia đoạn.

Không chạy lại pipeline offline khi chưa có nguồn: một số lệnh hiện có có thể ghi đè kết quả bằng đầu vào thiếu. Giữ baseline bất biến trong quá trình thử nghiệm.

## 7. Công nghệ đề xuất và điểm cần chốt

### 7.1. SLM

Đề xuất khởi đầu: **Qwen2.5-7B-Instruct, 7,61 tỷ tham số**. Model card công bố hỗ trợ tiếng Việt và đầu ra có cấu trúc; chất lượng trên corpus bóng đá vẫn phải đo. [Model card chính thức](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct).

Vai trò của SLM trong nhánh:

- Nhận dạng thực thể và trích xuất quan hệ ứng viên từ văn bản.
- Phân tích ý định, thực thể và điều kiện của câu hỏi thành dữ liệu có cấu trúc.
- Tổng hợp đáp án từ kết quả truy xuất và nguồn đã cung cấp.

SLM không thay thế việc thực thi Cypher và kiểm tra đường đi. Có thể chạy qua Ollama hoặc Transformers tùy phần cứng; chọn runtime sau pilot. Bản lượng tử vẫn cần ghi đúng mô hình gốc, cách lượng tử và cấu hình thực nghiệm.

Chưa yêu cầu fine-tune. Chỉ cân nhắc sau khi có dữ liệu huấn luyện/đánh giá tách biệt và lỗi cụ thể mà prompt hoặc truy xuất chưa giải quyết được.

### 7.2. Embedding

Đề xuất khởi đầu: **intfloat/multilingual-e5-base**, vector 768 chiều, giới hạn văn bản 512 token, dùng tiền tố `query:` cho câu hỏi và `passage:` cho đoạn nguồn. [Model card chính thức](https://huggingface.co/intfloat/multilingual-e5-base).

Lưu model ID/revision, tokenizer, cách pooling/chuẩn hóa, số chiều và cấu hình chia đoạn. Cùng một index phải dùng cùng cấu hình embedding cho tài liệu và câu hỏi. Đổi model hoặc số chiều cần tạo index/embedding phiên bản mới.

### 7.3. Neo4j và thư viện

- Giữ Neo4j làm kho quan hệ và bằng chứng; chưa quyết định chuyển sang Aura chỉ để thực hiện kế hoạch này.
- Dùng Neo4j driver cùng `neo4j-graphrag` nếu API phù hợp; có thể viết retriever riêng.
- Neo4j GraphRAG hỗ trợ LLM tùy chỉnh, mô hình Ollama và các retriever kết hợp Cypher. [Hướng dẫn chính thức](https://neo4j.com/docs/neo4j-graphrag-python/current/user_guide_rag.html).
- Kiểm tra tương thích thư viện với Neo4j 5.26 và môi trường Python thực tế trước khi khóa phiên bản.
- Máy bàn giao dùng Python 3.14 cho các kiểm tra hiện có. Runtime ML có thể cần môi trường Python riêng phù hợp; chưa coi việc cài PyTorch/SLM trên Python 3.14 là đã được kiểm chứng.
- Đo RAM/VRAM, thời gian tải model, tốc độ trích xuất và độ trễ hỏi đáp; chưa đặt cam kết thời gian phản hồi khi chưa có phần cứng.

### 7.4. Các quyết định cần hoàn tất ở pilot

| Quyết định | Cách chốt |
|---|---|
| Máy chạy SLM | Đo bộ nhớ và tốc độ trên 20 đoạn phát triển |
| Runtime/lượng tử hóa | Chọn cấu hình chạy được và giữ chất lượng chấp nhận được |
| Neo4j local hay Aura | Nhóm thống nhất nơi lưu, quyền truy cập và cách khôi phục |
| Corpus ban đầu | Chọn nguồn có revision khớp, ưu tiên cạnh có hỗ trợ nguồn |
| Ngưỡng linking/retrieval | Chọn trên tập phát triển, khóa trước khi chạy test |
| Ngưỡng chất lượng cuối | Chốt sau pilot; ghi là mục tiêu, không viết như kết quả đã đạt |

## 8. Tham khảo hai nguồn và cách áp dụng

1. [Bài Neo4j: GraphRAG chatbot với Unstructured.io](https://neo4j.com/blog/genai/graphrag-chatbot-unstructured-io/).
2. [graphadvantage/aura-chatbot, nhánh images-tables](https://github.com/graphadvantage/aura-chatbot/tree/images-tables).

Mẫu tham khảo tổ chức tài liệu thành các đoạn, thực thể và nội dung liên quan, dùng truy xuất kết hợp rồi hiển thị ngữ cảnh đã lấy. Nhóm áp dụng ý tưởng truy vết nguồn và xem đồ thị con, đồng thời bổ sung đường đi qua các quan hệ bóng đá.

| Nội dung mẫu | Cách áp dụng |
|---|---|
| Lớp tài liệu/đoạn văn | Bổ sung lên đồ thị chuẩn hóa hiện có |
| Hybrid retrieval và Cypher | Lấy đoạn nguồn, liên kết thực thể, tìm đường đi theo loại quan hệ |
| Đồ thị con của kết quả | Trả ID node/cạnh ổn định cho frontend |
| Phân tích ảnh/bảng bằng Unstructured.io | Để giai đoạn sau nếu corpus thực sự cần; Wikipedia text là ưu tiên đầu |
| Mô hình trong ví dụ | Thay bằng SLM có số tham số công bố phù hợp yêu cầu |

Ở [retriever.py](https://github.com/graphadvantage/aura-chatbot/blob/images-tables/backend/app/retrieval/retriever.py), mẫu quan hệ dùng biến `HAS_ENTITY` thiếu dấu `:` để giới hạn loại cạnh; formatter hiển thị cũng chưa đưa đầy đủ văn bản node lân cận vào context ngay tại hàm đó. Khi áp dụng cần kiểm tra truy vấn và payload thực gửi cho mô hình, không sao chép chỉ vì sơ đồ giao diện có hiển thị thêm node.

Đây là nhận xét từ đọc mã, không phải kết quả đã chạy repo mẫu. Giữ thông tin nguồn và giấy phép của các phần mã được tái sử dụng.

## 9. Kiến trúc đề xuất

### 9.1. Luồng làm giàu ngoại tuyến

```text
CSV sạch + bản chụp Wikipedia
  -> Kiểm tra revision, chuẩn hóa và chia đoạn
  -> SLM trích xuất thực thể/quan hệ ứng viên
  -> Liên kết thực thể với ID baseline
  -> Kiểm tra schema, bằng chứng, thời gian và danh tính
  -> Lưu ứng viên trong hàng chờ
  -> Duyệt và ghi lớp bằng chứng/phiên bản làm giàu riêng
```

### 9.2. Luồng hỏi đáp

```text
Câu hỏi
  -> Phân tích thực thể, ý định, điều kiện thời gian
  -> Tìm thực thể chuẩn + tìm đoạn văn liên quan
  -> Chọn mẫu truy vấn và tìm đường đi 1-3 hop
  -> Kiểm tra bằng chứng từng cạnh, hướng và điều kiện
  -> Đóng gói context gồm đường đi và văn bản nguồn
  -> SLM tổng hợp đáp án có dẫn nguồn
  -> Kiểm tra ID dẫn nguồn và cấu trúc kết quả
  -> Trả đáp án + nguồn + đồ thị con + phạm vi kết quả
```

Có thể tìm node bằng từ khóa/tên khác, hoặc bắt đầu từ đoạn văn rồi liên kết về thực thể. Không bắt buộc mọi câu hỏi phải đi qua cùng một đường truy xuất nếu làm giảm độ chính xác.

## 10. Lớp dữ liệu bổ sung trong Neo4j

Giữ các node/cạnh baseline dưới `VNFootballClean` và dataset đã có. Lớp RAG đề xuất sử dụng nhãn/namespace riêng, ví dụ `RAGDocumentV1`, `RAGChunkV1`, `RAGClaimV1`, cùng `corpus_id=vnfootball_rag_v1`.

```text
(RAGChunkV1)-[:PART_OF_DOCUMENT]->(RAGDocumentV1)
(RAGChunkV1)-[:NEXT_CHUNK]->(RAGChunkV1)
(RAGChunkV1)-[:MENTIONS]->(VNFootballClean)
(RAGChunkV1)-[:SUPPORTS]->(RAGClaimV1)
(RAGClaimV1)-[:SUBJECT]->(VNFootballClean)
(RAGClaimV1)-[:OBJECT]->(VNFootballClean)
```

| Loại | Thuộc tính tối thiểu |
|---|---|
| Document | `id`, `corpus_id`, `title`, `language`, `source_url`, `revision_id`, `content_sha256`, `retrieved_at`, thông tin giấy phép |
| Chunk | `id`, `corpus_id`, `document_id`, `section`, `position`, `text`, `source_span`, `embedding`, cấu hình embedding/chunking |
| Claim | `id`, `corpus_id`, `source_dataset`, `edge_id`, `subject_id`, `predicate`, `object_id`, thời gian, trạng thái duyệt |

Claim là node phát biểu để liên kết bằng chứng với quan hệ, vì quan hệ Neo4j không phải một node có thể nối trực tiếp bằng cạnh `SUPPORTS`. Với quan hệ baseline đã có, lưu `edge_id` và `source_dataset`; ứng viên mới dùng ID và trạng thái riêng.

Không dùng `elementId()` làm định danh bàn giao lâu dài giữa các lần import. Trả ID nghiệp vụ kèm dataset/corpus. Mọi truy vấn phải giới hạn đúng namespace để tránh lẫn dữ liệu lịch sử.

Tạo constraint theo `(corpus_id, id)`. Index vector và full-text cho hybrid chunk retrieval nên cùng nhắm `RAGChunkV1`; tên thực thể/alias có thể tìm qua một index riêng trên lớp thực thể. Kiểm tra hành vi thực tế của thư viện, không mặc định hai index trên hai loại node khác nhau sẽ kết hợp đúng.

Việc thêm claim mới không tự thay đổi 13.380 cạnh nền. Nếu quyết định tạo mạng làm giàu dùng cho phân tích, phải xuất snapshot mới, thống kê và đánh giá lại.

## 11. SLM trích xuất và liên kết thực thể

### 11.1. Đầu ra ứng viên

Mỗi ứng viên cần có:

- Tên thực thể trong văn bản và ID chuẩn nếu liên kết được.
- Loại thực thể.
- Nhãn quan hệ trong danh mục cho phép.
- `document_id`, `revision_id`, `chunk_id`, đoạn/trường chứng minh.
- Thời gian và cách xác định; giữ unknown khi nguồn không đủ.
- Cấu hình model, phiên bản prompt và phiên bản bộ xử lý.
- Trạng thái `candidate`, lý do cần duyệt và người/quy trình duyệt nếu có.

Đầu ra phải qua bộ kiểm tra JSON/schema. Không nhận quan hệ không có trong schema chỉ vì mô hình tự sinh tên nhãn khác.

### 11.2. Trình tự liên kết

1. So khớp page ID/URL và redirect đã xác minh.
2. So khớp tên chuẩn và alias theo đúng loại thực thể.
3. Dùng ngữ cảnh như vai trò, CLB, năm để đề xuất ứng viên khi cần.
4. Trùng tên hoặc chưa đủ thông tin thì để unresolved hoặc yêu cầu làm rõ.

Không gộp chỉ bằng độ giống chuỗi. Không lấy điểm tự tin do SLM tự khai báo làm precision. Tách lỗi phát hiện thực thể, lỗi linking và lỗi quan hệ trong báo cáo.

### 11.3. Duyệt quan hệ

Kiểm tra chủ thể/đối tượng, đúng hướng, đúng vai trò, phủ định, tin đồn, thử việc, đối thủ và thời gian. Chỉ `MENTIONS` thực thể trong cùng một đoạn không tạo ra cạnh nghiệp vụ giữa chúng.

Quan hệ không thể xác minh vẫn được giữ trong hàng chờ, không được đưa vào đường đi dùng làm căn cứ trả lời. Phân biệt trạng thái hỗ trợ nguồn tự động với kết quả kiểm tra thủ công.

## 12. Truy xuất và suy luận Multi-hop

### 12.1. Phiên bản đầu

SLM phân tích câu hỏi thành cấu trúc gồm intent, thực thể, điều kiện và phạm vi. Chương trình chọn truy vấn Cypher đã định nghĩa và truyền tham số. Mẫu truy vấn được kiểm tra trước dễ đánh giá hơn việc để mô hình tự sinh Cypher tùy ý ngay từ đầu.

Kết hợp:

- Full-text/alias để tìm thực thể.
- Vector và full-text trên đoạn nguồn để tìm bằng chứng.
- Truy vấn cấu trúc để giải câu hỏi nhiều bước hoặc liệt kê.
- Kiểm tra claim/bằng chứng tương ứng từng cạnh.

Có thể dùng `HybridCypherRetriever` hoặc retriever tùy chỉnh. Trong cả hai trường hợp, context cuối phải chứa văn bản chứng minh; một danh sách ID được vẽ trên giao diện chưa đủ.

### 12.2. Câu hỏi 2-hop đầu tiên

Ví dụ mẫu, chưa gán tên thật hoặc công bố đáp án thực nghiệm:

> Cầu thủ nào từng thi đấu cho cả CLB A và CLB B?

```text
CLB A <- PLAYED_FOR - Cầu thủ - PLAYED_FOR -> CLB B
```

Thực thể A/B lấy từ các CLB đã giải quyết định danh. Truy vấn cần chứng minh cả hai cạnh và giữ khoảng thời gian riêng. Câu hỏi không mặc định hai giai đoạn xảy ra đồng thời.

### 12.3. Câu hỏi 3-hop có thể mở rộng

> Những cầu thủ nào từng thuộc cùng một cấp đội tuyển với một cầu thủ từng thi đấu cho CLB A?

```text
CLB A <- PLAYED_FOR - Cầu thủ 1
                        |
                        NATIONAL_TEAM_AFFILIATION
                        v
                    Đội tuyển/cấp tuổi
                        ^
                        NATIONAL_TEAM_AFFILIATION
                        |
                    Cầu thủ 2
```

Đây là mẫu tìm đường đi ba cạnh. Cần loại trường hợp tự trả về cùng cầu thủ khi câu hỏi yêu cầu người khác, phân biệt cấp tuổi và nói rõ đây là cùng từng thuộc đội tuyển, không tự gọi là đồng đội cùng thời điểm nếu thiếu kiểm tra giao nhau của các giai đoạn.

Các câu HLV triệu tập/phát hiện/đào tạo trực tiếp cần nguồn tương ứng. Không đổi đường đi HLV–CLB–cầu thủ thành một khẳng định trực tiếp HLV đào tạo cầu thủ.

### 12.4. Giới hạn và kiểm tra

- Hỗ trợ tối đa 3 hop trong MVP; không duyệt toàn mạng không giới hạn.
- Đặt giới hạn số đường đi và lượng token context, cấu hình trên tập phát triển.
- Trả danh sách kết quả bị giới hạn như kết quả một phần; không dùng ngôn ngữ khẳng định liệt kê đầy đủ.
- Không dùng điều kiện năm khi dữ liệu unknown như thể đã biết chính xác.
- Kiểm tra thứ tự node/cạnh, hướng lưu và hướng duyệt riêng biệt.
- Nếu cần post-filter bằng chứng sau tìm kiếm, xử lý trường hợp quá ít kết quả còn hợp lệ; không giả định top-k ban đầu vẫn đủ sau lọc.
- Lỗi database/model là lỗi vận hành, không chuyển thành câu trả lời không có thông tin.

## 13. Tạo đáp án có dẫn nguồn

Context gửi cho SLM phải gồm câu hỏi, phạm vi dữ liệu, thực thể đã xác định, từng đường đi và các đoạn bằng chứng liên quan. Gán các source ID rõ ràng để mô hình có thể trích dẫn.

Prompt yêu cầu:

1. Chỉ khẳng định điều được context hỗ trợ.
2. Gắn nguồn cho các khẳng định chính.
3. Phân biệt quan hệ trực tiếp và kết quả qua nhiều bước.
4. Nêu giới hạn thời gian/độ đầy đủ khi cần.
5. Trả chưa đủ bằng chứng hoặc yêu cầu làm rõ thay vì đoán.

Bộ kiểm tra sau sinh xác nhận ID nguồn tồn tại, đường đi hợp lệ và cấu trúc đầu ra đúng. Kiểm tra ID không tự chứng minh nguồn thật sự hỗ trợ nội dung; vẫn cần đánh giá mức hỗ trợ của dẫn nguồn.

## 14. Hợp đồng tích hợp với nhánh chatbot

### 14.1. Phân công sở hữu

| Nhánh SLM–GraphRAG | Nhánh chatbot |
|---|---|
| Corpus, chia đoạn, embedding và index | Giao diện nhập câu hỏi và lịch sử hội thoại |
| NER, linking, trích xuất ứng viên | Các thành phần hiển thị đáp án/nguồn |
| Truy vấn và kiểm tra đường đi | Vẽ đồ thị con theo dữ liệu nhận được |
| Tạo đáp án và dẫn nguồn | Route HTTP bọc dịch vụ, xử lý trạng thái giao diện |
| Schema dùng chung và dữ liệu mẫu | Tích hợp schema đã thống nhất |
| Đánh giá phần trích xuất/truy xuất/sinh đáp án | Kiểm tra giao diện và tích hợp đầu cuối |

Đề xuất nhánh SLM sở hữu module `slm_graphrag/`; nhánh chatbot sở hữu `backend/` và `frontend/`. Thư mục `contracts/` là giao diện chung: thống nhất một người duyệt thay đổi schema, không sửa phá vỡ tương thích mà không báo nhánh còn lại.

### 14.2. Giao diện dịch vụ đề xuất

Tên hàm đề xuất: `answer_question(request) -> response`. Route HTTP dự kiến của nhánh chatbot: `POST /api/v1/ask`. Đây là hợp đồng đề xuất, chưa phải endpoint đang chạy.

Ví dụ request:

```json
{
  "question": "Cầu thủ nào từng thi đấu cho cả CLB A và CLB B?",
  "max_hops": 3,
  "top_k": 8,
  "evidence_policy": "source_supported",
  "year": null
}
```

Ràng buộc: câu hỏi không rỗng; `max_hops` từ 1 đến 3; `top_k` trong giới hạn do nhóm chốt; giá trị enum được kiểm tra. `source_supported` là chính sách lọc nguồn, không phải chứng nhận gold.

### 14.3. Trường response

| Trường | Nội dung |
|---|---|
| `schema_version` | Phiên bản hợp đồng, ví dụ `1.0` |
| `request_id` | Mã lượt hỏi để đối chiếu log |
| `status` | `answered`, `needs_clarification`, `insufficient_evidence` |
| `answer` | Câu trả lời tiếng Việt |
| `entities` | Mention, ID chuẩn, loại và ứng viên cần làm rõ |
| `nodes` | ID nghiệp vụ, dataset, tên, loại/nhãn cần hiển thị |
| `edges` | ID, dataset, source/target, nhãn, hướng và trạng thái bằng chứng |
| `paths` | Danh sách node ID/cạnh theo thứ tự duyệt, số hop, nguồn liên quan |
| `sources` | Source ID, document/chunk ID, revision, đoạn văn và URL |
| `claims` | Các khẳng định của đáp án liên kết với source ID và path/edge ID |
| `scope` | Snapshot/corpus, điều kiện áp dụng, tính đầy đủ và có bị giới hạn kết quả hay không |
| `warnings` | Giới hạn nguồn/thời gian/danh tính cần hiển thị |
| `timings` | Thời gian từng bước và toàn lượt hỏi |

Response lỗi vận hành được route HTTP biểu diễn bằng mã lỗi thích hợp cùng `request_id`; không giả lập một response `insufficient_evidence` cho lỗi kết nối.

Chốt object chi tiết của node, cạnh, path và source trong JSON Schema hoặc Pydantic trước khi tích hợp. Cạnh có hướng lưu khác hướng duyệt phải giữ đủ thông tin để frontend không vẽ sai nghĩa.

### 14.4. Mock và quản lý thay đổi

- Bàn giao sớm ít nhất ba response mẫu: có đáp án, cần làm rõ, thiếu bằng chứng; ghi rõ là mock.
- Frontend phát triển theo mock trong khi pipeline đang hoàn thiện.
- Phiên bản đầu ưu tiên trả JSON hoàn chỉnh; streaming là cải tiến sau, cần hợp đồng sự kiện riêng nếu triển khai.
- Không trả mật khẩu, chuỗi kết nối có thông tin xác thực hoặc prompt nội bộ không cần thiết cho trình duyệt.

## 15. Cấu trúc mã nguồn đề xuất

Các đường dẫn sau là kế hoạch tạo mới, không phải danh sách module đã tồn tại:

```text
slm_graphrag/
  config.py
  service.py                 # answer_question
  corpus/                    # nguồn, chia đoạn, manifest
  extraction/                # NER, relation extraction, linking
  indexing/                  # embeddings, indexes, import lớp RAG
  retrieval/                 # intent, entity resolution, Cypher templates
  generation/                # đóng gói context, prompt, sinh đáp án
  validation/                # schema, nguồn, đường đi, response
contracts/
  qa_v1.schema.json
  examples/                  # mock đã ghi rõ
prompts/
  entity_extraction_v1.txt
  relation_extraction_v1.txt
  question_analysis_v1.txt
  answer_generation_v1.txt
evaluation/
  extraction/                # nhãn phát triển/test và hướng dẫn
  qa/                        # câu hỏi, đáp án, đường đi và nguồn chuẩn
  runs/                      # cấu hình và kết quả thực nghiệm
tests/
  ...                        # kiểm thử chức năng mới có ý nghĩa
requirements-graphrag.txt
.env.example
```

Thư viện ML, model weights, cache tải model và credentials giữ ngoài Git. Vị trí corpus lớn và cơ chế bàn giao được ghi trong manifest, không tự cộng chúng vào repo.

## 16. Lộ trình đề xuất 10–14 ngày làm việc

Ước lượng cho một người phụ trách nhánh khi có thể tiếp cận nguồn và phần cứng. Đây không phải cam kết ngày hoàn thành; thời gian bổ sung nguồn và gán nhãn có thể làm thay đổi lịch.

| Mốc | Ngày dự kiến | Việc chính | Đầu ra/nghiệm thu |
|---|---|---|---|
| M0: Pilot và hợp đồng | 1–2 | Kiểm tra dữ liệu, nguồn, máy, model; chốt schema/mock | Chạy model/embedding trên 20 đoạn phát triển; API contract và danh sách giới hạn |
| M1: Corpus có phiên bản | 3–4 | Khôi phục/tải đúng nguồn, chia đoạn, gắn revision | Corpus và manifest, kiểm tra được nguồn của từng đoạn |
| M2: SLM trích xuất | 5–6 | NER, linking, quan hệ JSON, hàng chờ | Batch ứng viên và báo cáo lỗi trên tập phát triển |
| M3: Truy xuất 2-hop | 7–8 | Tạo index, mẫu truy vấn, kiểm tra hai bằng chứng | Một loại câu hỏi chạy đầu cuối và trả path hợp lệ |
| M4: Mở rộng và tích hợp | 9–10 | Thêm 3-hop, phân biệt thiếu nguồn, gắn nhánh chatbot | JSON theo hợp đồng; frontend hiển thị đúng node/cạnh/nguồn |
| M5: Đánh giá và bàn giao | 11–14 | Khóa cấu hình, chạy baseline/ablation, viết kết quả | Bộ đánh giá, số liệu thực đo, hướng dẫn tái lập và nội dung báo cáo |

Không chờ hoàn thành SLM mới giao mock cho nhánh chatbot. Không mở rộng ảnh/bảng hoặc fine-tune trước khi mốc 2-hop có bằng chứng hoạt động.

## 17. Danh sách công việc có thể tạo thành issue

- [ ] S01 — Kiểm tra checksum/schema và đóng băng baseline.
- [ ] S02 — Kiểm kê nguồn có revision khớp; lập danh sách thiếu.
- [ ] S03 — Đo pilot Qwen/E5, chốt runtime và phiên bản.
- [ ] S04 — Chốt JSON Schema request/response và ba mock.
- [ ] S05 — Xây corpus/chunking có manifest và truy vết nguồn.
- [ ] S06 — Xây NER/linking và relation extraction có hàng chờ.
- [ ] S07 — Xây lớp Document/Chunk/Claim và index Neo4j có namespace riêng.
- [ ] S08 — Xây phân tích câu hỏi và các mẫu truy vấn 1–3 hop.
- [ ] S09 — Đóng gói context, sinh đáp án và kiểm tra dẫn nguồn.
- [ ] S10 — Bàn giao dịch vụ cho nhánh chatbot, kiểm thử hợp đồng.
- [ ] S11 — Chuẩn bị/gán nhãn corpus và bộ câu hỏi độc lập.
- [ ] S12 — Chạy so sánh, phân tích lỗi, hoàn thiện hướng dẫn và báo cáo.

Các issue về corpus và gán nhãn nên bắt đầu sớm, không đợi đến ngày cuối. Chưa có người phụ trách cụ thể được chỉ định trong tài liệu; nhóm tự phân công khi lập issue.

## 18. Thiết kế đánh giá

### 18.1. Corpus trích xuất

Đề xuất bắt đầu với 100 đoạn được gán nhãn đầy đủ, bao phủ người/CLB/đội tuyển, nhiều chủ thể, phủ định, đối thủ, tin đồn, tên trùng và thời gian không rõ. Quy mô là đề xuất, không phải dữ liệu đã có.

- Tách khoảng 30 đoạn phát triển và 70 đoạn kiểm thử theo nhóm tài liệu/thực thể; tránh chia các đoạn gần trùng của cùng revision sang hai tập.
- Gán nhãn entity span, loại, ID chuẩn nếu xác định được, quan hệ, hướng, thời gian và bằng chứng.
- Hai người gán nhãn chéo một phần, ghi bất đồng và quy tắc thống nhất.
- So sánh baseline luật hiện có với SLM trên cùng corpus; ghi những thực thể không có wikilink mà mỗi phương pháp bỏ sót.
- Tính entity Precision/Recall/F1, linking accuracy và relation Precision/Recall/F1 sau chuẩn hóa; báo cả lỗi từng thành phần.

Mẫu chỉ gồm các cạnh đã trích xuất cho phép ước lượng precision của mẫu, không đủ để đo recall/F1 trích xuất. Không dùng một mẫu để vừa chỉnh prompt vừa báo kết quả cuối.

### 18.2. Bộ hỏi đáp

Đề xuất 80 câu: 20 câu 1-hop, 20 câu 2-hop, 20 câu 3-hop và 20 câu thiếu dữ liệu/không đủ bằng chứng/cần làm rõ. Mỗi câu có đáp án trong phạm vi snapshot, các đường đi hợp lệ và nguồn chuẩn.

- Chia 20 câu phát triển và 60 câu test; phân bố tương đối đều các nhóm.
- Gom các câu diễn đạt lại cùng một ý vào cùng một tập để giảm rò rỉ.
- Không đưa đáp án của bộ test vào prompt few-shot hoặc corpus RAG.
- Corpus nguồn và graph dùng chung là cơ sở tri thức hợp lệ; cần tách nhãn/câu hỏi đánh giá khỏi quá trình tinh chỉnh.
- Một câu có thể có nhiều đáp án hoặc đường đi đúng; gold phải hỗ trợ chấm nhiều phương án hợp lệ.
- Không dựng bộ test chỉ từ các câu mà hệ thống hiện tại tình cờ trả đúng.

### 18.3. Các cấu hình so sánh

| Cấu hình | Dữ liệu truy xuất |
|---|---|
| SLM thuần | Câu hỏi và chỉ dẫn, không cấp context truy xuất |
| RAG văn bản | Đoạn nguồn liên quan, không duyệt quan hệ bóng đá |
| GraphRAG | Đường đi qua quan hệ bóng đá cùng bằng chứng nguồn |

Giữ cùng SLM, corpus nguồn, câu hỏi, cấu hình sinh và ngân sách context tối đa hợp lý. Ghi lại lượng context thực tế. Có thể bổ sung phép bỏ thành phần để xem lợi ích của lọc bằng chứng, linking hoặc duyệt nhiều hop.

### 18.4. Chỉ số cần báo cáo

| Thành phần | Chỉ số |
|---|---|
| Trích xuất | Entity/relation Precision, Recall, F1; JSON hợp lệ; linking accuracy |
| Truy xuất | Recall@k đối với nguồn chuẩn, tỷ lệ truy xuất đường đi đúng |
| Đáp án | Độ đúng theo câu hỏi và theo từng nhóm hop; độ đầy đủ trong phạm vi |
| Nguồn | Dẫn nguồn tồn tại, nguồn thực sự hỗ trợ claim, độ bao phủ claim có nguồn |
| Từ chối/làm rõ | Tỷ lệ xử lý đúng câu thiếu dữ liệu và tỷ lệ từ chối nhầm câu trả lời được |
| Vận hành | RAM/VRAM, thời gian từng bước, độ trễ trung vị/P95, lỗi kết nối/model |

Kiểm tra tự động đường đi/ID là cần thiết nhưng không thay thế đánh giá nội dung dẫn nguồn. Có người đánh giá với hướng dẫn rõ ràng; không chỉ dùng chính SLM tạo đáp án để tự chấm.

## 19. Tiêu chí nghiệm thu

### 19.1. Tiêu chí chức năng bắt buộc

- [ ] Baseline CSV giữ nguyên checksum; mọi dữ liệu làm giàu có phiên bản riêng.
- [ ] Mô hình thực chạy được xác định rõ và có số tham số không quá 9B.
- [ ] SLM thực sự tham gia xử lý văn bản/câu hỏi, không chỉ được liệt kê trong báo cáo.
- [ ] Có bằng chứng truy được về tài liệu và revision cho các khẳng định của demo.
- [ ] Có tối thiểu một mẫu câu hỏi 2-hop và một mẫu 3-hop chạy đúng trên bộ ví dụ được kiểm tra thủ công.
- [ ] Từng path trả về nối được bằng các cạnh tồn tại, đúng hướng/ngữ nghĩa và đúng policy.
- [ ] Trường hợp tên mơ hồ, thiếu bằng chứng và thiếu điều kiện thời gian được xử lý rõ ràng.
- [ ] Response phù hợp hợp đồng, frontend có thể vẽ lại đường đi và mở nguồn.
- [ ] Có tập dev/test tách biệt, baseline so sánh và log kết quả thực nghiệm.
- [ ] Người khác có thể tái lập bằng hướng dẫn cài đặt, cấu hình và nguồn đã bàn giao.

### 19.2. Chất lượng định lượng

Chốt ngưỡng chất lượng sau pilot, trước khi chạy test. Có thể đặt mục tiêu precision cao cho quan hệ được đưa vào graph, nhưng không tuyên bố đã đạt trên 90% khi chưa có mẫu độc lập và phương pháp đánh giá.

Không nghiệm thu chỉ bằng việc ứng dụng chạy, có sơ đồ đẹp, đủ số node/cạnh hoặc có một câu demo đúng. Báo cáo phải nêu kết quả theo từng nhóm câu hỏi và các lỗi còn lại.

## 20. Kiểm thử và tái lập

Các lệnh dưới đây mô tả thao tác hiện có; chúng không cài SLM hoặc tạo pipeline mới trong kế hoạch.

```powershell
Set-Location -LiteralPath 'C:\Mạng XH\github-ready'
git status --short
git switch feature/slm-graphrag
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s football_graph -p "test_extraction.py" -v
```

Chỉ chuyển nhánh khi công việc chưa commit đã được xử lý thích hợp; tài liệu đang được xuất có thể chưa nằm trong commit của nhánh chức năng. Người clone dùng đường dẫn repo của mình, không chép nguyên đường dẫn máy bàn giao nếu khác.

`requirements.txt` hiện chủ yếu phục vụ trích xuất cơ sở; dependencies cho ML/GraphRAG phải được bổ sung và khóa trong `requirements-graphrag.txt` sau pilot. Không coi các module/CLI đề xuất là đã có để chạy ngay.

Kiểm tra baseline có thể dùng `Get-FileHash` trên hai CSV và so với mục 4.1. Việc chuẩn bị bàn giao trước đó đã chạy 35 kiểm thử lịch sử trên máy gốc và 19 kiểm thử trích xuất trên bản export với thư viện được cung cấp từ môi trường máy gốc. Đây không phải kết quả cài sạch SLM/GraphRAG trên máy mới.

Bản GitHub không có hai snapshot assignment và bản chụp Wikipedia. Bộ `test_*.py` lịch sử cần các dữ liệu đó; không chạy full suite rồi hiểu các lỗi thiếu file là lỗi của pipeline mới, cũng không bỏ qua chúng để tuyên bố đã kiểm định toàn bộ đồ thị.

Kiểm thử mới cần tập trung vào lỗi có ý nghĩa: alias/tên trùng, quan hệ ngược hướng, thiếu nguồn, năm unknown, đường đi không nối được, nguồn sai revision, response không hợp đồng và lỗi dịch vụ ngoài. Dùng fixture nhỏ có nhãn và kiểm thử tích hợp trên namespace thử nghiệm.

Mỗi lượt đánh giá lưu run ID, commit SHA, checksum baseline/corpus, model và revision, prompt hash, cấu hình index/retrieval/generation, phần cứng và kết quả. Ghi seed khi có; không cam kết tính tất định tuyệt đối trên mọi phần cứng.

## 21. Cấu hình kết nối và cộng tác Neo4j

Thông tin cấu hình tối thiểu dự kiến:

```dotenv
NEO4J_URI=neo4j://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=
NEO4J_DATABASE=neo4j
GRAPH_DATASET=vn_football_clean_20261109
RAG_CORPUS_ID=vnfootball_rag_v1
SLM_MODEL_ID=Qwen/Qwen2.5-7B-Instruct
EMBEDDING_MODEL_ID=intfloat/multilingual-e5-base
```

Đây là mẫu tên biến đề xuất, chưa phải cấu hình có hiệu lực của một ứng dụng mới. Cấu hình bí mật nằm trong môi trường hoặc tệp `.env` bị ignore; `.env.example` chỉ chứa giá trị mẫu.

- Neo4j cục bộ có thể phục vụ máy chủ ứng dụng trên cùng máy; `localhost` không phải địa chỉ người khác dùng để truy cập máy này.
- Nếu dùng chung qua mạng, thiết lập xác thực và đường kết nối phù hợp như VPN hoặc dịch vụ cloud; không mở database không xác thực để tiện chia sẻ.
- Nếu chọn Aura, mời người dùng và cấp quyền theo cơ chế của Aura; quyền GitHub độc lập với quyền database. [User management](https://neo4j.com/docs/aura/user-management/).
- `network_analysis/start_neo4j.ps1` còn đường dẫn máy cũ; không coi nó là lệnh triển khai dùng chung cho máy mới.
- Script nhập hiện có dùng MERGE theo dataset/ID, không tự xóa bản ghi đã biến mất khỏi CSV. Khi đổi snapshot, dùng namespace/database thử phù hợp và kiểm tra đầy đủ dữ liệu còn lại.
- Trước khi gộp lớp làm giàu vào môi trường chung, sao lưu và thống nhất người chịu trách nhiệm nhập dữ liệu để tránh hai nhánh cùng cập nhật không kiểm soát.

## 22. Quy trình Git và hạn chế conflict

1. Làm việc trên `feature/slm-graphrag`, commit theo các mốc nhỏ có đầu ra kiểm tra được.
2. Thống nhất contract với người làm chatbot trước khi sửa cấu trúc response.
3. Cập nhật `main` và tích hợp có kiểm soát; không ghi đè thay đổi của nhánh khác để giải conflict cho nhanh.
4. Khi thay contract, bàn giao mock và ghi thay đổi tương thích/phá vỡ tương thích.
5. Tạo PR mô tả vấn đề, hành vi mới, dữ liệu/namespace ảnh hưởng và kiểm tra đã chạy.
6. Sau merge, người phụ trách chatbot cập nhật từ `main` và chạy kiểm tra đầu cuối.

Nhánh chức năng không tự đồng bộ code từ nhánh còn lại. Hai phía có thể không conflict ở mức văn bản nhưng vẫn không chạy chung nếu một bên đổi tên trường, hàm hoặc ý nghĩa dữ liệu.

## 23. Rủi ro, xử lý và phạm vi mở rộng

| Rủi ro/điểm chưa chắc | Cách xử lý |
|---|---|
| Thiếu bản chụp nguồn trong GitHub | Kiểm kê và bàn giao riêng trước khi dựng corpus |
| Nhiều cạnh chưa có bằng chứng | Pilot trên tập có hỗ trợ nguồn; làm giàu có hàng chờ, không công nhận tự động |
| Tên người/CLB mơ hồ | Linking theo định danh và ngữ cảnh; hỏi lại khi cần |
| Câu hỏi thời gian vượt dữ liệu | Giữ unknown và nêu thiếu thông tin; không suy đang còn hiệu lực |
| SLM chạy chậm/không đủ bộ nhớ | Benchmark sớm, cấu hình lượng tử/batch hoặc máy dùng chung phù hợp |
| Thư viện hiện tại không khớp Neo4j/Python | Tạo môi trường ML riêng và khóa phiên bản sau kiểm chứng |
| Đồ thị con có node nhưng context thiếu văn bản | Kiểm tra payload gửi model và liên kết claim–source |
| Top-k tạo đáp án danh sách thiếu | Chạy truy vấn cấu trúc theo phạm vi; đánh dấu giới hạn/partial |
| API giữa hai nhánh thay đổi | Schema có phiên bản, mock và kiểm thử hợp đồng |
| Đổi graph nhưng giữ số liệu báo cáo cũ | Snapshot và kết quả phân tích gắn cùng version |

Phần mở rộng sau MVP: xử lý PDF/ảnh/bảng bằng Unstructured.io, reranker, Text2Cypher linh hoạt, fine-tune, streaming và tối ưu triển khai. Chỉ đưa vào sau khi chứng minh đường đi và bằng chứng của MVP hoạt động.

## 24. Checklist bàn giao cuối nhánh

- [ ] Mã nguồn module SLM–GraphRAG và schema tích hợp.
- [ ] Hướng dẫn cài sạch; dependencies và phiên bản tương thích đã kiểm tra.
- [ ] `.env.example` và hướng dẫn cấu hình máy local/cloud.
- [ ] Manifest baseline, corpus và quy trình khôi phục nguồn ngoài Git.
- [ ] Prompt có phiên bản và JSON mẫu cho trích xuất/câu hỏi/đáp án.
- [ ] Hàng chờ ứng viên, quyết định duyệt và cách tạo snapshot làm giàu.
- [ ] Chức năng 2-hop/3-hop có nguồn và response hiển thị được.
- [ ] Bộ gán nhãn, hướng dẫn đánh giá, split dev/test và tiêu chí chấm.
- [ ] Kết quả SLM thuần/RAG văn bản/GraphRAG, độ trễ và phân tích lỗi.
- [ ] Phần báo cáo mô tả mô hình ≤9B, schema, truy xuất và giới hạn dữ liệu.
- [ ] PR đã được người phụ trách chatbot kiểm tra hợp đồng và tích hợp.

## 25. Tài liệu liên quan

### Trong dự án

- [README gốc](../README.md).
- [Hướng dẫn bàn giao tổng thể](HANDOFF.md).
- [Danh mục dữ liệu](DATASETS.md).
- [Hướng dẫn GitHub](GITHUB.md).
- [Pipeline Wikipedia/Infobox/NLP hiện có](../football_graph/PIPELINE.md).
- [Báo cáo Neo4j của bộ chính](../football_graph/clean_neo4j/BAO_CAO.md).

### Nguồn kỹ thuật bên ngoài

- [Neo4j blog: GraphRAG chatbot và Unstructured.io](https://neo4j.com/blog/genai/graphrag-chatbot-unstructured-io/).
- [Repo tham khảo: aura-chatbot, images-tables](https://github.com/graphadvantage/aura-chatbot/tree/images-tables).
- [Mã retriever tham khảo](https://github.com/graphadvantage/aura-chatbot/blob/images-tables/backend/app/retrieval/retriever.py).
- [Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct).
- [Multilingual E5-base](https://huggingface.co/intfloat/multilingual-e5-base).
- [Neo4j GraphRAG Python — RAG user guide](https://neo4j.com/docs/neo4j-graphrag-python/current/user_guide_rag.html).
- [Neo4j Aura — quản lý người dùng](https://neo4j.com/docs/aura/user-management/).

Các lựa chọn và lộ trình trong tài liệu là đề xuất áp dụng cho dữ liệu của nhóm. Chỉ các số liệu được nêu rõ là kiểm tra baseline hoặc kết quả lịch sử mới phản ánh trạng thái đã có; các ngưỡng chất lượng, lịch triển khai và mô-đun mới cần được nhóm kiểm chứng khi thực hiện.
