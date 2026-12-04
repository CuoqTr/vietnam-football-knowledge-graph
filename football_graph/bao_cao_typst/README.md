# Chương 5–7 của báo cáo mạng bóng đá Việt Nam

Sao chép `chuong-5-7.typ` và thư mục `hinh/` vào cùng một thư mục trong dự án Typst. Thêm dòng sau vào tệp báo cáo chính, ngay sau chương 4:

```typst
#include "chuong-5-7.typ"
```

Tệp nội dung dùng cấp tiêu đề `=` cho chương và `==` cho mục. Số chương và mục tiếp nối thiết lập `heading` của tệp chính. Các hình và bảng được đánh số bằng bộ đếm của tài liệu.

Mở `ban-xem.typ` làm tệp chính để xem riêng ba chương, bắt đầu từ chương 5. Tệp này đặt khổ A4 và dùng Times New Roman. Bản PDF đã biên dịch nằm trong `output/pdf/`.

Các số liệu và ảnh giao diện lấy từ `football_graph/network_analysis`. Sơ đồ toàn mạng được vẽ từ `graph_data.json`, biểu đồ phân bố lấy từ `stats.json` và biểu đồ xếp hạng lấy từ `node_metrics.csv`. Số liệu rà soát ở mục 5.2 lấy từ `football_graph/audit_new`. Hai phiên bản dữ liệu được ghi riêng trong báo cáo.
