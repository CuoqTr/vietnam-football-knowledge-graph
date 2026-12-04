"""Create the report and a static comparison of two centrality rankings."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if (ROOT.parent / "analysis_vendor").is_dir():
    sys.path.insert(0, str(ROOT.parent / "analysis_vendor"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

stats = json.loads((ROOT / "stats.json").read_text(encoding="utf-8"))
with (ROOT / "node_metrics.csv").open(encoding="utf-8-sig", newline="") as file:
    rows = list(csv.DictReader(file))


def number(value, decimals=0):
    return f"{value:,.{decimals}f}".translate(str.maketrans(".,", ",."))


def top(metric, limit):
    return sorted(rows, key=lambda r: (-float(r[metric]), r["id"]))[:limit]


figure, axes = plt.subplots(1, 2, figsize=(13.6, 5.1), facecolor="#f5f7fa")
for axis, metric, title, color in zip(
    axes, ("pagerank", "betweenness"), ("PageRank", "Độ trung gian"),
    ("#176f82", "#8053a5"),
):
    leaders = top(metric, 8)[::-1]
    axis.set_facecolor("#f5f7fa")
    axis.barh([row["name"] for row in leaders], [float(row[metric]) for row in leaders], color=color)
    axis.set_title(title, loc="left", color="#1c2835", fontsize=13, weight="bold")
    axis.xaxis.set_major_formatter(FuncFormatter(lambda x, _: number(x, 3)))
    axis.xaxis.set_major_locator(MultipleLocator(.005 if metric == "pagerank" else .02))
    axis.spines[["left", "top", "right"]].set_visible(False)
    axis.spines["bottom"].set_color("#c8d0da")
    axis.tick_params(axis="both", colors="#425267", length=0, labelsize=9)
    axis.grid(axis="x", alpha=.25)
    axis.set_axisbelow(True)
figure.suptitle("Hai cách xếp hạng nút trong mạng bóng đá Việt Nam", x=.05, ha="left",
               fontsize=17, weight="bold", color="#1c2835")
figure.text(.05, .03, "Toàn mạng đã chuẩn hóa · PageRank giữ hướng · Độ trung gian bỏ hướng",
            color="#425267", fontsize=10)
figure.tight_layout(rect=(.035, .085, .98, .9), w_pad=4)
figure.savefig(ROOT / "rankings.png", dpi=145, facecolor=figure.get_facecolor())
plt.close(figure)

lines = [
    "# Phân tích mạng bóng đá Việt Nam", "",
    "Nguồn là hai CSV đã làm sạch ngày 09/11/2026. Mỗi cạnh gốc được lưu thành một quan hệ Neo4j, gồm loại quan hệ, ID gốc và trạng thái bằng chứng.",
    f"Neo4j Community {stats['neo4j']['version']} đã đối chiếu toàn bộ thuộc tính nút và cạnh với CSV. Thống kê loại quan hệ và truy vấn đường đi ngắn nhất chạy bằng Cypher. Các thuật toán xếp hạng và phân cụm chạy bằng {stats['algorithm_engine']} trên dữ liệu đọc lại từ Neo4j. Các điểm được ghi vào thuộc tính nút.", "",
    "## Thống kê cấu trúc", "",
    "| Chỉ số | Giá trị |", "|---|---:|",
]
for label, key, decimals in [
    ("Nút", "nodes", 0), ("Cạnh trong Neo4j", "raw_edges", 0),
    ("Cặp nút vô hướng duy nhất", "undirected_unique_pairs", 0),
    ("Bậc trung bình", "mean_degree", 2), ("Thành phần liên thông", "weak_components", 0),
    ("Nút trong thành phần lớn nhất", "component_sizes", 0), ("Nút cô lập", "isolates", 0),
    ("Hệ số phân cụm trung bình", "average_clustering", 3),
    ("Đường kính thành phần lớn nhất", "largest_component_diameter", 0),
    ("Độ dài đường đi trung bình trong thành phần lớn nhất", "largest_component_mean_distance", 2),
    ("Số cộng đồng Louvain", "louvain_communities", 0), ("Modularity", "modularity", 3),
    ("K-core lớn nhất", "max_kcore", 0),
]:
    value = stats[key][0] if key == "component_sizes" else stats[key]
    lines.append(f"| {label} | {number(value, decimals)} |")

lines.extend([
    f"| Mật độ vô hướng | {number(100 * stats['density_undirected'], 2)}% |",
    "", "PageRank dùng đồ thị đơn có hướng, hệ số 0,85. Mỗi quan hệ đồng đội được biểu diễn bằng hai chiều trong phép chiếu PageRank. Độ trung gian, closeness, k-core, Louvain và chỉ số cấu trúc dùng đồ thị đơn vô hướng, không trọng số. Louvain dùng seed 42 và độ phân giải 1. Các chỉ số phản ánh cấu trúc liên kết trong dữ liệu.",
    "", "## Xếp hạng", "",
])
for metric, title in (("pagerank", "PageRank"), ("betweenness", "Độ trung gian")):
    lines.extend([f"### {title}", "", f"| Hạng | Nút | Vai trò | {title} |", "|---:|---|---|---:|"])
    for i, row in enumerate(top(metric, 10), 1):
        lines.append(f"| {i} | {row['name']} | {row['type']} | {number(float(row[metric]), 6)} |")
    lines.append("")
lines.extend([
    "## Đường đi ngắn nhất chạy trong Neo4j", "",
])
for path in stats["neo4j_shortest_path"]:
    lines.append(" — ".join(path["nodes"]) + f" ({path['hops']} cạnh). Quan hệ theo thứ tự " + ", ".join(path["relations"]) + ".")
lines.extend([
    "Đây là kết quả trên toàn bộ các cạnh đã chuẩn hóa. Hai cạnh trong ví dụ cần được đối chiếu nguồn nếu dùng để kết luận về lịch sử huấn luyện.",
    "", "## Phạm vi bằng chứng", "",
    f"Tập cạnh khớp hộp thông tin Wikipedia có {number(stats['evidence_status']['infobox_source_supported'])} cạnh và {number(stats['supported_nodes'])} nút có ít nhất một cạnh trong tập. Khi bỏ hướng, tập này có {number(stats['supported_components'])} thành phần và thành phần lớn nhất có {number(stats['supported_largest'])} nút.",
    "Các chỉ số trên bảng dùng toàn mạng. Lọc theo bằng chứng trong HTML chỉ thay đổi phần hiển thị. Nếu phân tích riêng tập cạnh khớp nguồn, cần tính lại các điểm trên tập đó.",
    "", "## Mở trong Neo4j", "",
    "Chạy từng lệnh trong `queries.cypher` tại Neo4j Browser. Tab Graph hiển thị nút và cạnh với các truy vấn trả về `n, r, m` hoặc `p`.",
    "Để nhập vào một Neo4j đang chạy, cài các gói `neo4j networkx scipy`, đặt biến môi trường `NEO4J_USER` và `NEO4J_PASSWORD` nếu máy chủ bật xác thực, rồi chạy lệnh sau trong thư mục giải nén.", "",
    "```powershell", "python analyze_clean.py --uri bolt://127.0.0.1:7687 --database neo4j", "```", "",
    "Mỗi quan hệ đồng đội có một chiều lưu trữ vật lý trong Neo4j và thuộc tính `directed = false`. Trong Cypher, mẫu `-[r:TEAMMATE_AT_CLUB]-` cho phép truy vấn hai chiều.",
    "", "## Các tệp kết quả", "",
    "- `node_metrics.csv` chứa điểm và cộng đồng của từng nút.",
    "- `stats.json` chứa số liệu cấu trúc và các phép đối chiếu Neo4j.",
    "- `rankings.png` so sánh thứ hạng theo PageRank và độ trung gian.",
    "- `vn_football_network.html` mở trong trình duyệt để tìm tên, chọn nút và lọc quan hệ.",
    "- `queries.cypher` chứa truy vấn mẫu. Hai CSV, mã Python và mẫu HTML cho phép tái chạy.",
])
if (ROOT / "neo4j.dump").exists():
    position = lines.index("## Mở trong Neo4j") + 2
    lines[position:position] = [
        "Gói có `neo4j.dump`, chứa dữ liệu và các điểm thuật toán. Để dùng bản sao này với Neo4j Community 5.26 trên Windows, dừng một phiên Neo4j mới dành riêng cho dự án và chạy lệnh dưới đây từ thư mục cài Neo4j. Thay đường dẫn bằng thư mục chứa `neo4j.dump`.", "",
        "```powershell",
        '.\\bin\\neo4j-admin.bat database load neo4j --from-path="C:\\duong-dan\\thu-muc-giai-nen"',
        "```", "",
        "Sau khi nạp, khởi động phiên đó và mở Neo4j Browser. Nếu cần nhập thêm vào một cơ sở dữ liệu đang có dữ liệu khác, dùng cách nhập CSV bên dưới.",
        "[Tài liệu Neo4j về dump và load](https://neo4j.com/docs/operations-manual/current/backup-restore/offline-backup/)", "",
    ]
(ROOT / "BAO_CAO.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
