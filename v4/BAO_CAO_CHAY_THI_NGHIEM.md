# Báo cáo chạy thí nghiệm Beamspace V4

Các kết quả số trong Mục V và Bảng I của bài báo đã được tái lập. Quy trình thí nghiệm mở rộng V4 dừng ở CP2-A sau khi lưu 252/400 trường hợp do lỗi xử lý kết quả không khả thi. [Bài báo](Beamspace_V4/paper/main.pdf) · [Quy trình V4](Beamspace_V4/README.md#3-checkpoint-khoa-học--chạy-theo-thứ-tự)

## Môi trường và phiên bản mã

Thí nghiệm chạy trong `.venv` với Python 3.11.15, NumPy 2.4.6, SciPy 1.17.1, CVXPY 1.9.4 và Clarabel 0.11.1. Mã tự sinh dữ liệu từ cấu hình và seed. [Danh sách thư viện](Beamspace_V4/runs/environment.txt) · [Thông tin máy chạy](Beamspace_V4/runs/system.txt)

Hash từng tệp của cả 6 tệp Python khớp với manifest smoke và các manifest của những lượt chạy sau. SHA-256 tổng hợp của 6 tệp là `7a3185874b3aa523f214ab67b2ad8d5f4600b548c316d7d51620d27157674af2`. [Manifest CP2-A](Beamspace_V4/runs/cp2a/manifest.json)

## Quá trình chạy và kết quả

| Mốc | Cách chạy | Kết quả |
| --- | --- | --- |
| Smoke / CP1 | Hai cấu hình pilot, mỗi cấu hình một seed. Chạy vét cạn và tìm kiếm bằng ràng buộc cắt với SciPy. | Khớp 6/6 giá trị $d_C,d_S,d_J$. Audit không phát hiện mâu thuẫn. Khi chạy lại từ checkpoint, kết quả giữ nguyên. [Audit](Beamspace_V4/runs/smoke/audit.log) |
| CP0 | Chạy bản sao nguyên vẹn của `analytic_v2.py` trong thư mục đầu ra và đối chiếu với CSV lịch sử. | Khớp 150/150 trường hợp, gồm 6 trường hợp theo định lý và 144 cấu hình ULA. Trong lưới ULA, 129/144 cấu hình có $\Delta>0$, với mức tăng lớn nhất là 7 tọa độ. [Đối chiếu](Beamspace_V4/runs/cp0/compare.log) · [CSV](Beamspace_V4/runs/cp0/results.csv) |
| CP2 | Chạy vét cạn với Clarabel trên cùng hai cấu hình pilot, rồi đối chiếu với vét cạn SciPy. | Khớp 6/6 giá trị, audit đạt. [Audit](Beamspace_V4/runs/cp2/audit.log) · [CSV](Beamspace_V4/runs/cp2/extended.csv) |
| CP2-A pilot | Quét 40 cấu hình ngưỡng cảm nhận, mỗi cấu hình một seed, dùng Clarabel và tìm kiếm bằng ràng buộc cắt. | Hoàn tất 40/40 trường hợp và qua audit. [Audit](Beamspace_V4/runs/cp2a_pilot/audit.log) · [CSV](Beamspace_V4/runs/cp2a_pilot/extended.csv) |
| CP2-A đầy đủ | Quét cùng 40 cấu hình, mỗi cấu hình 10 seed (`1000–1009`), tổng cộng 400 trường hợp. | Dừng sau 252/400 trường hợp. Đã audit dữ liệu lưu trong checkpoint và xuất 252 dòng kết quả hoàn tất. [Audit](Beamspace_V4/runs/cp2a/audit.log) · [CSV một phần](Beamspace_V4/runs/cp2a/extended.csv) |

Kết quả hai cấu hình pilot khớp Bảng I. Với 2 AP và 2 người dùng, $(d_C,d_S,d_J)=(2,2,3)$, nên $\Delta=1$. Với 2 AP và 1 người dùng, $(d_C,d_S,d_J)=(1,2,2)$, nên $\Delta=0$.

## Sự kiện lỗi ở CP2-A

Lệnh CP2-A đầy đủ được chạy từ thư mục `Beamspace_V4`.

```bash
../.venv/bin/python code/extended.py --stage slack --backend clarabel \
  --method cuts --seeds 10 --limit 100 --out runs/cp2a
```

Chương trình dừng ở case `0025-1002` với `KeyError: 'support'`. Cấu hình này có 2 AP, mỗi AP 3 anten, 2 người dùng, kênh lệch nửa ô DFT, ngưỡng SINR 6 dB và ngưỡng cảm nhận bằng 10% độ lợi tối đa của bài toán chỉ cảm nhận. [Manifest](Beamspace_V4/runs/cp2a/manifest.json) · [Log lỗi](Beamspace_V4/runs/cp2a/run.log#L253)

Checkpoint cho thấy khi dùng toàn bộ 6 tọa độ, bài toán chỉ truyền thông và bài toán đồng thời đều không khả thi (`I`), trong khi bài toán chỉ cảm nhận khả thi (`F`). Khi gặp trạng thái `full_infeasible`, `solve_case()` trả kết quả không có trường `support`. Sau đó `run_case()` đọc trực tiếp `C['support']` để kiểm tra hợp các tập tọa độ, nên chương trình dừng trước khi ghi dòng kết quả hoàn chỉnh của case. [Nhánh trả kết quả](Beamspace_V4/code/run.py#L124) · [Dòng xảy ra lỗi](Beamspace_V4/code/extended.py#L50)

## Trạng thái và bước tiếp theo

Case `0025-1001` là trường hợp cuối cùng lưu thành công. Audit đã kiểm tra 38.111 cặp tập tọa độ khả thi và không khả thi trong checkpoint. CSV một phần có 252 trường hợp hoàn tất. Các mốc từ CP3 trở đi chưa chạy.

Đề xuất xử lý nhánh `full_infeasible` để case được ghi đúng trạng thái, rồi chạy lại CP2-A với cùng cấu hình và seed trong thư mục đầu ra mới. Manifest kiểm tra hash mã nguồn khi tiếp tục checkpoint. Việc chỉnh sửa mã cần được xác nhận trước khi thực hiện.
