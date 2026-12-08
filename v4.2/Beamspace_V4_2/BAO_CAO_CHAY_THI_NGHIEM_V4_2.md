# Báo cáo chạy thí nghiệm Beamspace V4.2

Lượt chạy ngày 07/12/2026 đã qua CP6.0 và CP6.3. Khi mở rộng lên 480 ca ở CP6.2, chương trình dừng tại ca `0000-1000` do lỗi kiểu dữ liệu trong bước khôi phục nghiệm shared. Checkpoint giữ đủ sáu ca đã hoàn tất tại CP6.3. [Giao thức V4.2](Beamspace_V4_2/README.md) · [Log thực thi](Beamspace_V4_2/runs/protocol.log)

## Môi trường và phiên bản mã

Lượt chạy dùng mã V4.2 tại commit `4f3c794` và sử dụng lại môi trường V4.1 với Python 3.11.15, NumPy 2.4.6, SciPy 1.17.1, CVXPY 1.9.4 và Clarabel 0.11.1. Hash mã nguồn khớp với bản ghi trước khi chạy. [Môi trường](Beamspace_V4_2/runs/environment.txt) · [Thông tin máy](Beamspace_V4_2/runs/system.txt) · [Hash mã nguồn](Beamspace_V4_2/runs/source.sha256)

## Các mốc đã chạy

| Mốc | Thực hiện | Kết quả |
| --- | --- | --- |
| CP6.0 | Chạy kiểm tra hồi quy và kiểm tra PSD, 150 ca giải tích, 6 ca đối chứng Clarabel. | Đạt. Clarabel trả đúng 3 ca khả thi và 3 ca không khả thi. [Kiểm tra hồi quy](Beamspace_V4_2/runs/cp6_0/unit_regression.log) · [Kiểm tra PSD](Beamspace_V4_2/runs/cp6_0/unit_shared.log) · [CSV giải tích](Beamspace_V4_2/runs/cp6_0/analytic_shared.csv) · [Log Clarabel](Beamspace_V4_2/runs/cp6_0/clarabel.log) |
| CP6.3 | Chạy sáu ca shared được chọn, với Clarabel, phương pháp ràng buộc cắt và `--limit 100`. | Đạt. Cả 6/6 ca có nghiệm shared và cận trên trùng cận dưới. Audit kiểm tra 1.974 cặp tập tọa độ khả thi và không khả thi. [Kết quả từng ca](Beamspace_V4_2/runs/cp6_shared/cp63_gate.log) · [Audit](Beamspace_V4_2/runs/cp6_shared/cp63_audit.log) |
| CP6.2 | Bỏ bộ lọc `--case` và tiếp tục trên cùng manifest. | Dừng ở ca mới đầu tiên `0000-1000`. SQLite vẫn có 6/480 ca đã hoàn tất từ CP6.3. [Log lỗi](Beamspace_V4_2/runs/cp6_shared/run.log) · [Manifest](Beamspace_V4_2/runs/cp6_shared/manifest.json) |

## Lỗi khôi phục nghiệm shared

Lượt chạy sử dụng lệnh sau từ thư mục `Beamspace_V4_2`.

```bash
../../.venv/bin/python code/extended.py --stage shared --backend clarabel \
  --method cuts --seeds 10 --limit 100 --out runs/cp6_shared
```

Ca `0000-1000` có seed 1000, 2 AP, 3 anten mỗi AP, 1 người dùng, kênh `grid`, ngưỡng SINR 0 dB và ngưỡng cảm nhận bằng 20% mức tối đa của bài toán chỉ cảm nhận. Lỗi xuất hiện khi kiểm tra tập tọa độ `[0]`. [Manifest](Beamspace_V4_2/runs/cp6_shared/manifest.json) · [Log tái hiện](Beamspace_V4_2/runs/cp6_shared/cp62_repro.log)

Trong `recover()`, ma trận tích lũy `R` nhận kiểu `float64` từ ma trận hiệp phương sai của luồng cảm nhận. Vectơ `w` mang kiểu `complex128`, nên số hạng `q - np.outer(w, w.conj())` cũng có kiểu phức. Phép cộng tại chỗ `R += ...` yêu cầu ghi kết quả vào mảng thực và NumPy phát sinh lỗi `_UFuncOutputCastingError`. [Dòng mã xảy ra lỗi](Beamspace_V4_2/code/shared_exact.py#L17)

Lỗi được tái hiện với cùng ca và tham số trong một checkpoint SQLite trong bộ nhớ. Lượt chính đã lưu 23 lượt kiểm tra tập tọa độ của ca này trước khi dừng. Ca `0000-1000` chưa có bản ghi hoàn chỉnh hoặc kết luận về tính khả thi. [Log tái hiện](Beamspace_V4_2/runs/cp6_shared/cp62_repro.log)

## Dữ liệu đã lưu và bước tiếp theo

Audit lại checkpoint sau sự cố đã kiểm tra 2.010 cặp tập tọa độ khả thi và không khả thi. CSV hiện có chứa sáu ca hoàn tất của CP6.3. CP6.2 chưa đạt điều kiện đủ 480 ca và các mốc sau chưa chạy. [Audit một phần](Beamspace_V4_2/runs/cp6_shared/cp62_partial_audit.log) · [CSV sáu ca](Beamspace_V4_2/runs/cp6_shared/cp63_results.csv) · [Checkpoint SQLite](Beamspace_V4_2/runs/cp6_shared/checkpoint.sqlite)

Hướng xử lý là khởi tạo `R` bằng kiểu số phức tương thích và bổ sung kiểm tra hồi quy cho trường hợp ma trận hiệp phương sai thực đi cùng vectơ phức. Sau khi sửa, chạy lại CP6.0 và CP6.3 bằng mã mới trước khi tiếp tục CP6.2. Lượt chạy dùng mã đã sửa cần thư mục đầu ra mới vì manifest khóa hash mã nguồn. [Quy tắc khôi phục và bàn giao](Beamspace_V4_2/README.md#12-checkpoint-kỹ-thuật-và-bàn-giao)
