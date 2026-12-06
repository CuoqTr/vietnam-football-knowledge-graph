# Bản đồ thư mục `football_graph`

Tài liệu này mô tả cây thư mục hiện có trong `football_graph/`, gồm mã nguồn, dữ liệu, báo cáo, kết quả sinh ra và cache. Các file nằm trực tiếp trong `football_graph/` được phân loại riêng ở Bảng 2; Bảng 1 liệt kê các thư mục cùng nội dung bên trong. Cache và file biên dịch là sản phẩm sinh tự động, không phải đầu vào dữ liệu chính.

## Bảng 1. Thư mục và nội dung bên trong

| Thư mục | Vai trò và các file |
|---|---|
| [`football_graph/__pycache__/`](football_graph/__pycache__/) | Cache Python sinh tự động: `build_dataset.cpython-312.pyc`, `extract_relations.cpython-312.pyc`, `extract_relations.cpython-314.pyc`, `resolve_entities.cpython-312.pyc`, `test_chatbot.cpython-312.pyc`, `test_chatbot.cpython-314.pyc`, `test_extraction.cpython-312.pyc`, `test_extraction.cpython-314.pyc`, `wiki_client.cpython-312.pyc`, `wiki_client.cpython-314.pyc`. Có thể tạo lại khi chạy Python. |
| [`football_graph/audit_new/`](football_graph/audit_new/) | Kết quả rà soát và chuẩn hóa graph: [`README.md`](football_graph/audit_new/README.md) giải thích phạm vi; `audit_summary.json` tổng kết; `change_log.csv` ghi thay đổi; `edges_need_review.csv`, `quarantined_edges.csv` lưu cạnh cần xem/cách ly; `edges_normalized.csv`, `edges_source_supported.csv` là các tập cạnh; `nodes_normalized.csv`, `nodes_source_supported.csv` là các tập nút; `evidence.csv` lưu bằng chứng; `live_url_check.json`, `source_checks.csv` ghi kiểm tra nguồn; `missing_titles.json` lưu tiêu đề thiếu; `node_issues.csv`, `node_mapping.csv` ghi vấn đề và ánh xạ nút. |
| [`football_graph/bao_cao_typst/`](football_graph/bao_cao_typst/) | Nguồn báo cáo Typst. [`README.md`](football_graph/bao_cao_typst/README.md) mô tả cách ghép chương; các file `.typ` ở thư mục này gồm `ban-xem.typ`, `chuong-5-7.typ`, `chuong-5-neo4j.typ`, `chuong-6-7-neo4j.typ`, `chuong-8-ket-luan.typ`, `muc-1-2-gioi-thieu-thiet-ke-mang.typ`, `muc-2-1-den-2-3-thu-thap-xu-ly.typ`, `muc-4-1-den-4-3-phan-tich-mang.typ`, `tien-xu-ly-du-lieu.typ`. Các bản xem trước, ảnh và PDF nằm trong thư mục con được liệt kê bên dưới. |
| [`football_graph/bao_cao_typst/.qa_chuong_5/`](football_graph/bao_cao_typst/.qa_chuong_5/) | File xem trước/QA chương 5: `preview.typ`, `preview.pdf`, `page-1.png`, `page-2.png`; `library_file_transfer.py` và `library_hosted_apps.py` là file hỗ trợ môi trường xem trước. |
| [`football_graph/bao_cao_typst/.qa_chuong_6_7/`](football_graph/bao_cao_typst/.qa_chuong_6_7/) | File xem trước/QA chương 6–7: `combined.typ`, `combined.pdf`, `preview.typ`, `preview.pdf`, `page-1.png` đến `page-4.png`; có hai file hỗ trợ `library_file_transfer.py`, `library_hosted_apps.py`. |
| [`football_graph/bao_cao_typst/.qa_ket_luan/`](football_graph/bao_cao_typst/.qa_ket_luan/) | File xem trước/QA phần kết luận: `chapter5.typ`, `combined.typ`, `combined.pdf`, `preview.typ`, `page-1.png`; có hai file hỗ trợ `library_file_transfer.py`, `library_hosted_apps.py`. |
| [`football_graph/bao_cao_typst/.qa_muc_1_2/`](football_graph/bao_cao_typst/.qa_muc_1_2/) | File xem trước/QA mục 1–2: `preview.typ`, `preview.pdf`, `page-1.png`, `page-2.png`; có hai file hỗ trợ `library_file_transfer.py`, `library_hosted_apps.py`. |
| [`football_graph/bao_cao_typst/.qa_muc_2_revision/`](football_graph/bao_cao_typst/.qa_muc_2_revision/) | Bản xem trước của lần sửa mục 2: `preview.typ`, `preview.pdf`. Thư mục [`transfer/`](football_graph/bao_cao_typst/.qa_muc_2_revision/transfer/) chứa `library_file_transfer.py`, `library_hosted_apps.py` phục vụ môi trường xem trước. |
| [`football_graph/bao_cao_typst/.qa_muc_4_revision/`](football_graph/bao_cao_typst/.qa_muc_4_revision/) | Bản xem trước của lần sửa mục 4: `preview.typ`, `preview.pdf`, `page-1.png` đến `page-4.png`. Thư mục [`transfer/`](football_graph/bao_cao_typst/.qa_muc_4_revision/transfer/) chứa `library_file_transfer.py`, `library_hosted_apps.py`. |
| [`football_graph/bao_cao_typst/.qa_preprocess/`](football_graph/bao_cao_typst/.qa_preprocess/) | File xem trước/QA phần tiền xử lý: `chapter.typ`, `preview.typ`, `preview.pdf`, `page-1.png` đến `page-3.png`; có `library_file_transfer.py`, `library_hosted_apps.py`. |
| [`football_graph/bao_cao_typst/hinh/`](football_graph/bao_cao_typst/hinh/) | Hình minh họa báo cáo: `phan-bo-quan-he.png`, `toan-mang.png`, `tra-cuu-nut.png`, `xep-hang.png`. |
| [`football_graph/bao_cao_typst/hinh-neo4j/`](football_graph/bao_cao_typst/hinh-neo4j/) | Hình kết quả Neo4j dùng trong báo cáo: `mang-ket-qua.png`, `xephang.png`. |
| [`football_graph/bao_cao_typst/output/`](football_graph/bao_cao_typst/output/) | Thư mục chứa sản phẩm biên dịch. Thư mục [`pdf/`](football_graph/bao_cao_typst/output/pdf/) có `chuong-5-7.pdf`, bản PDF chương 5–7. |
| [`football_graph/chatbot/`](football_graph/chatbot/) | Ứng dụng chatbot hỏi đáp trên Neo4j: `app.py` cung cấp API/web app, `graph.py` truy vấn và dựng câu trả lời từ graph, `llm.py` lập kế hoạch truy vấn qua endpoint model, `requirements.txt` liệt kê phụ thuộc, `README.md` hướng dẫn chạy, `__init__.py` đánh dấu package. Giao diện và cache nằm trong thư mục con. |
| [`football_graph/chatbot/__pycache__/`](football_graph/chatbot/__pycache__/) | Cache bytecode sinh tự động của chatbot: `__init__.cpython-314.pyc`, `app.cpython-314.pyc`, `graph.cpython-314.pyc`, `llm.cpython-314.pyc`. |
| [`football_graph/chatbot/static/`](football_graph/chatbot/static/) | Tài nguyên frontend chatbot: `index.html` chứa giao diện web. |
| [`football_graph/clean_neo4j/`](football_graph/clean_neo4j/) | Script nhập/đối chiếu và phân tích bộ dữ liệu sạch dùng cho Neo4j: `analyze_clean.py`, `EmbeddedCypher.java`, `DumpApi.java`, `DumpInspect.java`; `make_report.py` tạo biểu đồ/báo cáo. `queries.cypher` là truy vấn mẫu; `node_metrics.csv`, `stats.json` là kết quả; `rankings.png`, `vn_football_network.html` là biểu đồ và viewer; [`BAO_CAO.md`](football_graph/clean_neo4j/BAO_CAO.md) diễn giải kết quả. |
| [`football_graph/cleaned_2026_11_09/`](football_graph/cleaned_2026_11_09/) | Bộ dữ liệu chính đã làm sạch: `vn_football_nodes_clean.csv` chứa nút, `vn_football_edges_clean.csv` chứa cạnh. |
| [`football_graph/network_analysis/`](football_graph/network_analysis/) | Phân tích lịch sử trên hai CSV bóng đá gốc. `analyze.py`, `import_neo4j.py`, `run_queries.py`, `verify_viewer.py` lần lượt phân tích, nhập, chạy truy vấn và kiểm tra viewer; `start_neo4j.ps1` khởi động Neo4j. `viewer_template.html` là mẫu giao diện. `queries.cypher` là truy vấn; [`README.md`](football_graph/network_analysis/README.md), [`REPORT.md`](football_graph/network_analysis/REPORT.md) mô tả phương pháp/kết quả. CSV/JSON gồm `communities.csv`, `database_verification.json`, `graph_data.json`, `neo4j_query_results.json`, `node_metrics.csv`, `stats.json`, `top_betweenness.csv`, `top_degree.csv`, `top_kcore.csv`, `top_pagerank.csv`, `viewer_verification.json`; các hình/kết quả xem gồm `network.graphml`, `network.html`, `network.png`, `rankings.png`, `viewer_desktop.png`, `viewer_mobile.png`. |
| [`football_graph/new/`](football_graph/new/) | Hai CSV phiên bản chuẩn hóa khác: `vn_football_nodes_n.csv`, `vn_football_edges_n.csv`; không thay thế bộ chính nếu chưa xác nhận phiên bản. |
| [`football_graph/output/`](football_graph/output/) | Kết quả sửa graph ban đầu: `nodes.csv`, `edges.csv` là graph đã chỉnh; `nodes_review.csv`, `edges_review.csv` giữ bản ghi cần rà soát; `stats.json` thống kê; `knowledge_graph_fixed.txt` là bản văn bản dễ đọc. |
| [`football_graph/pipeline_data/`](football_graph/pipeline_data/) | Dữ liệu trung gian của pipeline Wikipedia: `aliases.json`, `candidates.json`, `expanded_collection_plan.json`, `expanded_missing_titles.json`, `extraction_issues.json`, `extraction_manifest.json`, `resolution_manifest.json`, `seeds.json`, `type_cache_v1.json`. Nội dung trang đã thu thập, cache và CSV đầu ra nằm trong các thư mục con. |
| [`football_graph/pipeline_data/cache/`](football_graph/pipeline_data/cache/) | Thư mục cache API/survey của pipeline; hiện không có file trong cây làm bản đồ này. |
| [`football_graph/pipeline_data/pages/`](football_graph/pipeline_data/pages/) | Nơi lưu các trang Wikipedia đã thu thập để tái sử dụng ngoại tuyến; hiện không có file trong cây làm bản đồ này. |
| [`football_graph/pipeline_data/output/`](football_graph/pipeline_data/output/) | Đầu ra pipeline: `nodes.csv`, `edges.csv` là graph ứng viên; `evidence.csv` nối cạnh với nguồn; `nlp_candidates.csv` và `review_queue.csv` là hàng chờ duyệt; `manual_audit_initial_unlabeled.json` là mẫu audit chưa gán nhãn; `stats.json` tổng hợp số liệu. |
| [`football_graph/release/`](football_graph/release/) | Bản graph phát hành và kiểm định: `vn_football_nodes.csv`, `vn_football_edges.csv`, `edge_evidence.csv`, `stats.json`, `validation.json`; `import_neo4j.cypher` là lệnh nhập. `edge_audit_100.json`, `independent_audit_200.csv`, `nlp_review_log.json`, `excluded_records.csv` lưu audit, rà soát NLP và bản ghi loại. [`README.md`](football_graph/release/README.md) mô tả phạm vi và giới hạn. |
| [`football_graph/survey/`](football_graph/survey/) | Kết quả khảo sát nguồn/số lượng ứng viên: `article_inventory.csv`, `category_counts.csv`, `summary.json`; dữ liệu khảo sát danh sách gồm `foreign_list_entries.csv`, `foreign_players_list.wikitext`, `list_summary.json`; mẫu sự nghiệp gồm `career_sample.csv`, `career_sample_summary.json`; [`BAO_CAO_KHAO_SAT.md`](football_graph/survey/BAO_CAO_KHAO_SAT.md) ghi phương pháp và kết quả. |
| [`football_graph/topic_network/`](football_graph/topic_network/) | Mạng chủ đề cầu thủ–HLV: `nodes.csv`, `edges.csv`, `people_nodes.csv`, `people_edges.csv` là các graph; `network.graphml`, `people_network.graphml` là bản GraphML; `evidence.csv`, `scope_review.csv`, `competition_evidence.csv`, `coach_player_context.csv`, `movement_events.csv` lưu bằng chứng/ngữ cảnh; `stats.json` thống kê; `coach_player_network.png` hình mạng. [`README.md`](football_graph/topic_network/README.md) mô tả phạm vi và giới hạn. |

## Bảng 2. File trực tiếp trong `football_graph/`

| File | Phân loại | Tóm tắt |
|---|---|---|
| [`.gitignore`](football_graph/.gitignore) | Cấu hình | Quy tắc Git ignore riêng cho thư mục `football_graph`. |
| [`audit_user_graph.py`](football_graph/audit_user_graph.py) | Kiểm tra dữ liệu | Chuẩn hóa/rà soát graph người dùng và tạo báo cáo kiểm tra nguồn, nút, cạnh. |
| [`build_assignment_network.py`](football_graph/build_assignment_network.py) | Xây graph | Dựng mạng theo phạm vi bài tập trong nước, với kiểm tra phạm vi và bằng chứng. |
| [`build_dataset.py`](football_graph/build_dataset.py) | Pipeline/dữ liệu | Xuất graph từ ứng viên Infobox, kiểm tra endpoint và tách riêng hàng chờ NLP. |
| [`build_topic_network.py`](football_graph/build_topic_network.py) | Xây graph | Dựng mạng chủ đề cầu thủ–HLV, sự kiện và ngữ cảnh. |
| [`collect_expanded_scope.py`](football_graph/collect_expanded_scope.py) | Thu thập dữ liệu | Mở rộng thu thập trang Wikipedia cho phạm vi graph mở rộng. |
| [`collect_wikipedia.py`](football_graph/collect_wikipedia.py) | Thu thập dữ liệu | Chọn seed từ khảo sát và tải các trang Wikipedia tiếng Việt/Anh. |
| [`discover_assignment_rosters.py`](football_graph/discover_assignment_rosters.py) | Thu thập/khám phá | Tìm ứng viên cầu thủ từ danh sách đội hình Wikipedia; không tự biến tên mơ hồ thành nút đã xác minh. |
| [`domestic_scope_reviews.json`](football_graph/domestic_scope_reviews.json) | Quyết định rà soát | Các quyết định thủ công liên quan phạm vi nội địa. |
| [`evaluate_extraction.py`](football_graph/evaluate_extraction.py) | Đánh giá | Chuẩn bị audit thủ công độc lập và tính precision khi có nhãn; không dùng unit test thay thế đánh giá. |
| [`extract_relations.py`](football_graph/extract_relations.py) | Trích xuất | Trích quan hệ từ Infobox và NLP theo luật, kèm bằng chứng và trạng thái rà soát. |
| [`input_original.txt`](football_graph/input_original.txt) | Dữ liệu đầu vào | Bản văn bản graph ban đầu dùng để truy vết quá trình sửa. |
| [`PIPELINE.md`](football_graph/PIPELINE.md) | Tài liệu | Phạm vi, các bước, lệnh chạy và giới hạn của pipeline thu thập/trích xuất. |
| [`pipeline.py`](football_graph/pipeline.py) | Pipeline/điều phối | Entry point chạy thu thập tùy chọn, trích xuất, phân giải, dựng dữ liệu và báo cáo. |
| [`README.md`](football_graph/README.md) | Tài liệu | Điểm bắt đầu cho các phiên bản dữ liệu, công cụ và hướng dẫn trong `football_graph`. |
| [`rebuild_expanded_network.py`](football_graph/rebuild_expanded_network.py) | Xây graph | Dựng lại graph mở rộng từ dữ liệu Wikipedia đã lưu theo phạm vi cấu hình. |
| [`relation_schema.json`](football_graph/relation_schema.json) | Schema | Danh mục/định nghĩa loại quan hệ dùng trong quá trình dựng và kiểm tra graph. |
| [`release_graph.py`](football_graph/release_graph.py) | Phát hành dữ liệu | Tạo bộ graph phát hành có bằng chứng, lọc và trạng thái kiểm định. |
| [`release_review_exclusions.json`](football_graph/release_review_exclusions.json) | Quyết định rà soát | Các bản ghi/điều kiện loại khỏi bản phát hành sau rà soát. |
| [`render_topic_network.py`](football_graph/render_topic_network.py) | Trực quan hóa | Tạo hình PNG cho mạng chủ đề từ dữ liệu đã dựng. |
| [`repair_graph.py`](football_graph/repair_graph.py) | Sửa dữ liệu | Sửa bảo thủ bản graph văn bản/CSV đầu vào; không tự bổ sung bằng chứng bên ngoài. |
| [`requirements.txt`](football_graph/requirements.txt) | Cấu hình phụ thuộc | Danh sách thư viện Python cho pipeline cơ bản. |
| [`resolve_entities.py`](football_graph/resolve_entities.py) | Phân giải thực thể | Phân giải endpoint qua redirect và langlinks Wikipedia, không gộp tên bằng fuzzy matching. |
| [`reviewed_competition_context.json`](football_graph/reviewed_competition_context.json) | Dữ liệu đã rà soát | Ngữ cảnh giải đấu/mùa dùng khi đối chiếu sự kiện trong mạng chủ đề. |
| [`reviewed_facts.json`](football_graph/reviewed_facts.json) | Dữ liệu đã rà soát | Các phát biểu/quan hệ được đối chiếu thủ công, dùng làm dữ liệu đầu vào có thể xem xét lại. |
| [`reviewed_nlp_release.json`](football_graph/reviewed_nlp_release.json) | Dữ liệu đã rà soát | Quyết định duyệt các ứng viên NLP cho bản phát hành. |
| [`score_release_audit.py`](football_graph/score_release_audit.py) | Đánh giá | Tính kết quả từ audit đã hoàn tất; không tự điền nhãn còn thiếu. |
| [`survey_career_sample.py`](football_graph/survey_career_sample.py) | Khảo sát | Lấy mẫu trang sự nghiệp và thống kê liên kết CLB trong trường sự nghiệp. |
| [`survey_lists.py`](football_graph/survey_lists.py) | Khảo sát | Khảo sát danh sách Wikipedia để bổ sung ứng viên; giữ ứng viên chưa định danh ở trạng thái chờ. |
| [`survey_scale.py`](football_graph/survey_scale.py) | Khảo sát | Đếm ứng viên từ thể loại Wikipedia, xử lý phân trang, cache và langlink. |
| [`test_assignment_network.py`](football_graph/test_assignment_network.py) | Kiểm thử | Kiểm tra bất biến và giới hạn phạm vi của graph bài tập. |
| [`test_chatbot.py`](football_graph/test_chatbot.py) | Kiểm thử | Kiểm tra hành vi chatbot và các hàm truy vấn/trình bày liên quan. |
| [`test_expanded_network.py`](football_graph/test_expanded_network.py) | Kiểm thử | Kiểm tra hồi quy graph mở rộng, định danh, số lượng và bằng chứng. |
| [`test_extraction.py`](football_graph/test_extraction.py) | Kiểm thử | Kiểm tra các trường hợp trích xuất tổng hợp; không phải bộ đo precision thực tế. |
| [`test_topic_network.py`](football_graph/test_topic_network.py) | Kiểm thử | Kiểm tra phạm vi, bằng chứng và các quy tắc của graph chủ đề. |
| [`vn_football_edges.csv`](football_graph/vn_football_edges.csv) | Dữ liệu gốc | Các cạnh của bộ CSV bóng đá gốc dùng trong một số lượt phân tích lịch sử. |
| [`vn_football_nodes.csv`](football_graph/vn_football_nodes.csv) | Dữ liệu gốc | Các nút của bộ CSV bóng đá gốc dùng trong một số lượt phân tích lịch sử. |
| [`wiki_client.py`](football_graph/wiki_client.py) | Thư viện dùng chung | Client Wikipedia, cache phản hồi và tiện ích đọc/ghi dữ liệu nguồn. |
| [`write_run_report.py`](football_graph/write_run_report.py) | Báo cáo/chất lượng | Kiểm tra tính toàn vẹn dữ liệu đầu ra và ghi báo cáo tóm tắt lượt chạy. |

> Lưu ý: các thư mục cùng tên phiên bản khác nhau chứa snapshot/kết quả của các lượt dựng riêng. Đọc README tương ứng và không cộng số liệu giữa các bộ nếu chưa xác định rõ bộ nào là nguồn chính.
