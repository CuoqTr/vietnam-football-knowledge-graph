# Giai đoạn 1 SLM–GraphRAG

Để kiểm tra dữ liệu và mở chatbot cùng các giai đoạn sau, dùng [hướng dẫn chung](SLM_GRAPHRAG.md).

## Phạm vi và bàn giao

- [Manifest baseline](../evaluation/phase1/baseline_manifest.json) ghi checksum của hai CSV bất biến và kết quả kiểm kê nguồn. Cả 555 phiên bản Wikipedia mà 2.319 cạnh Infobox tham chiếu đều có wikitext cục bộ. Đây là kiểm tra phiên bản để chuẩn bị corpus. Mỗi đoạn dùng làm bằng chứng vẫn cần kiểm tra nội dung.
- [Hợp đồng QA v1.0](../contracts/README.md) và [ba mock](../contracts/examples/) cung cấp dữ liệu để nhánh chatbot làm giao diện trước. Hợp đồng đặt tên route `POST /api/v1/ask`. Việc chạy endpoint và tích hợp Neo4j thuộc các giai đoạn sau.
- [Tập phát triển](../evaluation/phase1/dev_cases.json) có 20 mẫu Infobox tiếng Việt từ 20 phiên bản nguồn. Các mẫu là quan hệ `PLAYED_FOR` với một tên CLB trong mỗi trường và đủ hai mốc năm. Script đọc lại Infobox và kiểm tra nguồn của từng cạnh trước khi chạy. Tập này dùng để thử runtime, định dạng kết quả và ghi nhận lỗi ban đầu.

## Cấu hình thử nghiệm

Máy thử chạy Windows, Python 3.14, Intel Core i5-11400H, khoảng 8 GB RAM và RTX 2050 4 GB.

| Thành phần | Cấu hình |
|---|---|
| SLM | Qwen2.5-7B-Instruct 7,61 tỷ tham số, GGUF Q2_K chính thức, llama.cpp build 13004 qua Vulkan trên RTX 2050. Context 1.024 token, một yêu cầu mỗi lượt và tối đa 160 token đầu ra. |
| Embedding | Multilingual E5-base, ONNX INT8 trên CPU, 4 luồng, mỗi lượt một đầu vào. Ghép cặp `query:` và `passage:`, pooling trung bình theo attention mask rồi chuẩn hóa L2, 768 chiều, tối đa 512 token. |

Q2_K được chọn để chạy thử với VRAM hiện có. Hai mô hình được chạy lần lượt trên cùng máy.

## Kết quả thử nghiệm ngày 05/12/2026

| Phép thử | Kết quả trên tập phát triển | Tài nguyên đo được |
|---|---|---|
| [Qwen](../evaluation/phase1/qwen_run.json) | **20/20** đầu ra là JSON object và khớp cả 5 trường. Trung vị **1,69 giây**, P95 **1,90 giây** mỗi đoạn trong lượt ghi số liệu bộ nhớ. | RAM tiến trình đỉnh **1.561 MiB**. VRAM toàn GPU đạt **2.810/4.096 MiB** ở lần lấy mẫu sau khi xử lý. |
| [E5](../evaluation/phase1/e5_run.json) | Tạo đủ **20 vector đoạn** và **20 vector truy vấn**. Mỗi truy vấn tìm được đoạn cặp trong vị trí đầu. Trung vị **18,53 ms** mỗi đoạn và **13,67 ms** mỗi truy vấn. | RAM tiến trình đỉnh **594 MiB**. |

Lượt Qwen đầu tiên mất khoảng **42,47 giây** cho yêu cầu đầu, sau khi server đã nạp xong mô hình. Ở lượt ghi bộ nhớ, thời gian nạp là **14,31 giây** và yêu cầu đầu mất **2,20 giây**.

Phép thử Qwen dùng các trường Infobox ngắn đã chọn sẵn. Truy vấn E5 được tạo từ tên cầu thủ và CLB trong chính tập 20 đoạn. Cả hai kết quả dùng để chọn cấu hình ban đầu. Chất lượng trên văn bản dài, quan hệ khác, tên mơ hồ và hỏi đáp multi-hop cần được đo khi có tập kiểm thử riêng.

## Tái lập

Từ thư mục dự án `C:\Mạng XH`, dùng Python 3.14. Các kiểm tra hợp đồng dùng dữ liệu trong dự án. Lệnh thử mô hình cần bản chụp Wikipedia cục bộ và các tệp mô hình đã ghim.

```powershell
python -m venv .venv
$env:WITH_EXTENSION = '0'
.\.venv\Scripts\python.exe -m pip install -r requirements-graphrag.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_qa_contract.py" -v
$pages = 'football_graph\pipeline_data\pages'
.\.venv\Scripts\python.exe -X utf8 scripts/run_phase1_pilot.py --pages $pages --check-only
```

Đặt tệp mô hình và runtime vào các đường dẫn dưới đây. `runtime/` và `.venv/` nằm ngoài Git. Script kiểm tra SHA-256 của các weights và tokenizer, tự chạy và đóng tiến trình llama-server trên `127.0.0.1`. `--list-devices` của llama.cpp cho biết tên thiết bị Vulkan trên máy chạy.

| Tải từ nguồn | Vị trí |
|---|---|
| [llama.cpp Windows Vulkan build 13004](https://github.com/ggml-org/llama.cpp/releases/tag/b13004) | Giải nén vào `runtime/phase1/llama-b13004/` |
| [Qwen2.5-7B-Instruct GGUF Q2_K](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/blob/bb5d59e06d9551d752d08b292a50eb208b07ab1f/qwen2.5-7b-instruct-q2_k.gguf) | `runtime/phase1/models/qwen2.5-7b-instruct-q2_k.gguf` |
| [E5-base bản ONNX INT8 và tokenizer](https://huggingface.co/intfloat/multilingual-e5-base/tree/d128750597153bb5987e10b1c3493a34e5a4502a/onnx) | `runtime/phase1/e5/model_qint8_avx512_vnni.onnx` và `runtime/phase1/e5/tokenizer.json` |

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/run_phase1_pilot.py --pages $pages `
  --llama-server 'runtime\phase1\llama-b13004\llama-server.exe' `
  --qwen-model 'runtime\phase1\models\qwen2.5-7b-instruct-q2_k.gguf' `
  --llama-device Vulkan1 --gpu-layers 29 --output 'runtime\phase1\qwen-result.json'
.\.venv\Scripts\python.exe -X utf8 scripts/run_phase1_pilot.py --pages $pages `
  --e5-dir 'runtime\phase1\e5' --output 'runtime\phase1\e5-result.json'
```

Các đoạn Infobox dùng trong mock đến từ [bài Vũ Văn Quyết tại phiên bản 75624361](https://vi.wikipedia.org/w/index.php?oldid=75624361). Thông tin tác giả nằm trong lịch sử chỉnh sửa Wikipedia và nội dung trích dẫn được ghi nguồn theo [Điều khoản sử dụng Wikimedia](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use).
