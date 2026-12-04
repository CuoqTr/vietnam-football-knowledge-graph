# Neo4j, thống kê và thuật toán mạng bóng đá

Đầu vào duy nhất là hai CSV gốc trong `football_graph`, không dùng số liệu các bộ dữ liệu khác. Không sửa CSV đầu vào.

- Kết quả phân tích: [REPORT.md](REPORT.md).
- Sơ đồ tương tác offline: [network.html](network.html).
- Số liệu đầy đủ: [stats.json](stats.json), [node_metrics.csv](node_metrics.csv), [communities.csv](communities.csv).
- Ảnh: [network.png](network.png), [rankings.png](rankings.png).
- Neo4j: [database_verification.json](database_verification.json) được tạo **sau khi nhập và đọc đối chiếu thành công**.
- Kiểm tra sơ đồ: [viewer_verification.json](viewer_verification.json).
- Câu lệnh thống kê, xếp hạng, đường đi ngắn nhất và graph view: [queries.cypher](queries.cypher).
- Kết quả chạy thực tế các truy vấn: [neo4j_query_results.json](neo4j_query_results.json).

## Neo4j cục bộ

Neo4j Community 5.26.0, database `neo4j`, Browser `http://127.0.0.1:7474`, Bolt `bolt://127.0.0.1:7687`.
Chọn **No authentication**. Phiên bản dùng riêng cho dự án, chỉ lắng nghe `127.0.0.1` và tắt xác thực cho thao tác trên máy này.

Namespace: nhãn `VNFootball`, thuộc tính `dataset='vn_football_original_csv'`. Có nhãn bổ sung `Player`, `Coach`, `Club`, `NationalTeam`. Người có cả hai vai trò được gán `Player` và `Coach`. Giữ ID và tên tiếng Việt, URL Wikipedia; 14 loại quan hệ ánh xạ sang mã Cypher trong `analyze.py`, giữ mô tả gốc tại `relation_vi`.

Java trên Windows không khởi chạy đúng từ thư mục có dấu, nên runtime hoạt động và dữ liệu Neo4j nằm tại:

```text
C:\Users\Asus\.codex\visualizations\2026\11\08\01a1bb88-9ea6-72e3-84ec-b38366f60279\football-neo4j\data
```

Java đi cùng nằm trong `football-java` cạnh thư mục trên. Giữ hai thư mục này khi dùng lại database. Các ZIP và bản giải nén ban đầu trong `network_analysis/runtime` chỉ phục vụ cài đặt, không phải nơi lưu database hoạt động.

Nếu Neo4j chưa chạy, từ thư mục `C:\Mạng XH`:

```powershell
& .\football_graph\network_analysis\start_neo4j.ps1
```

Chạy trong terminal riêng; nhấn Ctrl+C để dừng. Nếu đang chạy thì không khởi động thêm phiên khác.

## Tái tạo

Thư viện nằm trong `football_graph/analysis_vendor`, không thay đổi Python toàn máy. Phiên bản phân tích đã dùng: NetworkX 3.7, neo4j driver 6.4.1, SciPy 1.18.1. Matplotlib có sẵn trong môi trường.

```powershell
python .\football_graph\network_analysis\analyze.py
python .\football_graph\network_analysis\import_neo4j.py
python .\football_graph\network_analysis\verify_viewer.py
python .\football_graph\network_analysis\run_queries.py
```

Lệnh nhập dùng MERGE theo dataset và ID, chạy lại cùng hai CSV không nhân đôi dữ liệu. Đây là cập nhật theo ID, không xóa các bản ghi cũ nếu sau này thay bộ CSV bằng dữ liệu ít hơn; nên dùng namespace khác cho một snapshot khác. Có thể kết nối máy chủ có xác thực bằng biến môi trường `NEO4J_USER`, `NEO4J_PASSWORD` và tham số `--uri`, `--database`.

PageRank, betweenness, closeness, k-core, WCC và Louvain được **chạy bằng NetworkX**, kết quả nhập vào Neo4j. Không cài plugin GDS và không tuyên bố đã chạy các thuật toán bằng GDS. Đường đi ngắn nhất trong `queries.cypher` chạy trực tiếp bằng Neo4j.

Tài liệu chính thức: [nhập CSV](https://neo4j.com/docs/getting-started/data-import/csv-import/), [betweenness](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.centrality.betweenness_centrality.html), [cộng đồng Louvain](https://neo4j.com/docs/graph-data-science/current/algorithms/louvain/).
