# Beamspace V4 — Hướng dẫn thực nghiệm cho nghiên cứu sinh (01/12/2026)

## 1. Mục tiêu và phiên bản
Bản chuẩn khoa học: `paper/main.tex` và `paper/references.bib` (V3.1, giữ nguyên). Mô hình chính: perfect CSI, một steering vector coherent, một luồng sensing chuyên dụng, sensing gain chỉ từ luồng này, mỗi AP có giới hạn công suất riêng. Tối ưu số tọa độ DFT dùng chung, không phải số RF chain. Ba bài toán C/S/J sử dụng cùng kênh, ngưỡng và ngân sách. Delta = dJ − max(dC,dS) chỉ xác định nếu ba bài toán khả thi. Không dùng lại dữ liệu IJCS.

V4 bổ sung `code/extended.py`: kiểm tra hợp support C/S (tất cả support tối thiểu khi N<=8 và hai khoảng đã đóng), fixed per-AP top-K, greedy log-det diversity, ablation bỏ global cuts, sweep ngưỡng sensing, ngưỡng tuyệt đối chuẩn hóa, và nhánh shared illumination. `code/run.py` giữ oracle chính V3.1 và thêm lựa chọn ngưỡng tuyệt đối, ablation. `README_V3_1.md` và `results/` lịch sử được giữ làm tham chiếu, không chạy tiếp checkpoint lịch sử bằng code mới.

## 2. Cài đặt
Python 3.11/3.12 khuyến nghị; CPU, không cần GPU. Giải nén, mở PowerShell tại thư mục Beamspace_V4.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip freeze > environment.txt
```
Linux/macOS: `source .venv/bin/activate`. Nếu PowerShell chặn activate, dùng `.\.venv\Scripts\python.exe` thay cho `python`. SciPy và NumPy bắt buộc; CVXPY/Clarabel dành cho oracle SOCP độc lập và nhánh covariance sensitivity. Kiểm tra `python -c "import numpy,scipy,cvxpy,clarabel; print(cvxpy.installed_solvers())"`.

## 3. Checkpoint khoa học — chạy theo thứ tự
Mỗi lệnh dưới đây chạy từ thư mục gốc. `--seeds` là số seed cho mỗi cấu hình. Để khôi phục, chạy lại đúng lệnh và output. Không chạy đồng thời vào cùng thư mục.

### CP0 — kiểm chứng định lý
```bash
python code/analytic_v2.py
```
150 cấu hình (6 xây dựng giải tích, 144 ULA). So sánh `code/results.csv` với `results/analytic_reproduced.csv`. 129/144 penalty dương trên lưới ULA; không phải xác suất. GO nếu khớp công thức và enumeration.

### CP1 — pilot và audit
```bash
python code/extended.py --stage pilot --backend scipy --method enumerate --limit 30 --out runs/cp1_enum
python code/extended.py --stage pilot --backend scipy --method cuts --limit 30 --out runs/cp1_cuts
python code/audit.py runs/cp1_enum runs/cp1_cuts
python code/export_extended.py runs/cp1_cuts
python code/extended.py --stage pilot --backend scipy --method cuts --limit 30 --out runs/cp1_cuts
```
GO: 6/6 khoảng cardinality trùng, không mâu thuẫn F/I, lần chạy lại không thêm case. Kỳ vọng (dC,dS,dJ)=(2,2,3) và (1,2,2). Ở case 1, 9 hợp support phân biệt từ các support tối thiểu riêng: 3 F, 6 I. Không kết luận mọi hợp đều thất bại.

### CP2 — oracle độc lập
```bash
python code/extended.py --stage pilot --backend clarabel --method enumerate --limit 30 --out runs/cp2
python code/audit.py runs/cp1_enum runs/cp2
python code/export_extended.py runs/cp2
```
GO: không có mâu thuẫn và 6/6 dimension đóng khớp. Clarabel giải SOCP primal; conic separation vẫn dùng SciPy và kiểm tra chứng nhận. Không tự ý nới tolerance. Nếu chưa đóng, lưu log và điều tra.

### CP2-A — sweep tránh chỉ khảo sát sát biên
```bash
python code/extended.py --stage slack --backend clarabel --method cuts --seeds 1 --limit 100 --out runs/cp2a_pilot
python code/extended.py --stage slack --backend clarabel --method cuts --seeds 10 --limit 100 --out runs/cp2a
python code/audit.py runs/cp2a
python code/export_extended.py runs/cp2a
```
40 cấu hình x 10 seed = 400 case. Ngưỡng sensing là 0.1/0.25/0.4/0.55/0.7 lần sensing-only ceiling, SINR 0/6 dB. Cùng seed theo ngưỡng. Kiểm tra penalty tại ngưỡng thấp và trung bình, giữ cả full-infeasible. Đây là sweep ngưỡng, chưa phải robust margin certificate. Nếu chỉ có penalty sát giới hạn, báo cáo đúng kết quả.

### CP3 — exact benchmark, union support và baseline
```bash
python code/extended.py --stage small --backend clarabel --method enumerate --seeds 1 --limit 300 --out runs/cp3_pilot_enum
python code/extended.py --stage small --backend clarabel --method cuts --seeds 1 --limit 300 --out runs/cp3_pilot_cuts
python code/audit.py runs/cp3_pilot_enum runs/cp3_pilot_cuts
python code/extended.py --stage small --backend clarabel --method enumerate --seeds 5 --limit 300 --out runs/cp3_enum
python code/extended.py --stage small --backend clarabel --method cuts --seeds 5 --limit 300 --out runs/cp3_cuts
python code/audit.py runs/cp3_enum runs/cp3_cuts
python code/export_extended.py runs/cp3_cuts
```
48 cấu hình x 5 seed = 240 case. N=6,8. GO đề xuất: không có mâu thuẫn F/I, >=95% bài toán có full-support F đóng khoảng. Báo riêng tỷ lệ full I và ?. Với mọi cặp support tối thiểu C/S đã chứng nhận, thống kê số hợp phân biệt F/I/?; nếu `task_unknown>0`, danh sách hợp chưa đầy đủ. So sánh global top-K, fixed equal per-AP K, log-det heuristic và cận tối ưu. Các baseline là heuristic cụ thể, không phải bản sao thuật toán trong tài liệu tham khảo.

### CP3-C — ablation global cut
```bash
python code/extended.py --stage small --backend clarabel --method noglobal --seeds 5 --limit 300 --out runs/cp3_noglobal
python code/audit.py runs/cp3_cuts runs/cp3_noglobal
python code/export_extended.py runs/cp3_noglobal
```
Chỉ bỏ global affine cuts, giữ downward exclusion của support I. So sánh oracle calls, khoảng LB/UB, wall-clock chạy mới trên cùng máy. Các cột `*_new_calls` tính search chính, không bao gồm baseline/union chạy sau; `elapsed` bao gồm tất cả. Không so runtime lần resume. Nếu master không giải tối ưu hoặc oracle ?, giữ khoảng mở.

### CP4 — scaling và ngưỡng tuyệt đối
```bash
python code/extended.py --stage scale --backend clarabel --method cuts --seeds 1 --limit 30 --out runs/cp4_pilot
python code/extended.py --stage scale --backend clarabel --method cuts --seeds 30 --limit 100 --out runs/cp4
python code/audit.py runs/cp4
python code/export_extended.py runs/cp4
python code/extended.py --stage absolute --backend clarabel --method cuts --seeds 10 --limit 100 --out runs/cp4_absolute
python code/audit.py runs/cp4_absolute
python code/export_extended.py runs/cp4_absolute
```
Scale 64 cấu hình x 30 seed = 1920 case, N=16–64. Absolute 32 cấu hình x 10 =320 case, eta=0.2/0.4 trên steering chuẩn hóa; không phải đơn vị radar vật lý. Chỉ chạy sau CP3. Báo cận, unknown, runtime và chi phí tìm kiếm. Không mặc định bound đóng khi N lớn. Mỗi MILP có time limit 30 giây; `--limit` là số vòng search, không phải tổng runtime.

### CP4-A — mô hình mở rộng shared illumination (sensitivity riêng)
```bash
python code/extended.py --stage shared --backend clarabel --method cuts --seeds 1 --limit 100 --out runs/cp4_shared_pilot
python code/audit.py runs/cp4_shared_pilot
python code/export_extended.py runs/cp4_shared_pilot
```
48 cấu hình nhỏ, có thể tăng `--seeds 5` bằng output mới. Sensing gain = sum_j |a^H w_j|², gồm cả communication và dedicated. Không dùng SOCP dedicated để kết luận shared I. Tối ưu covariance relaxation chỉ tạo ứng viên thông qua eigenvector/randomized recovery; objective solver không phải upper certificate. Mỗi ứng viên rank-one phải kiểm tra trực tiếp SINR, power, gain. LB_shared=max(LB_C,LB_S); đúng vì bỏ sensing stream vẫn thỏa C và gộp illumination của các luồng thành một vector sensing bằng phép chiếu theo a^H W không tăng công suất từng AP. UB_shared từ witness. Shared ? không bị gán I. Không tuyên bố minimum shared chính xác trừ khi LB=UB. Đây là sensitivity ngoài mô hình chính V3.1, không tái sử dụng số liệu IJCS. Không khẳng định SDR exact cho shared. Nhánh này chưa được chạy với CVXPY trong môi trường giao gói.

### CP5 — holdout
```bash
python code/extended.py --stage holdout --backend clarabel --method cuts --seeds 50 --limit 100 --out runs/cp5
python code/audit.py runs/cp5
python code/export_extended.py runs/cp5
```
64 cấu hình x 50 = 3200 case, seed 100000–100049 khác tập development. Khóa code và tham số trước khi chạy. Không chọn lọc kết quả. Nếu điều chỉnh thuật toán theo holdout, cần tập xác nhận mới.

## 4. Khôi phục và dữ liệu
Manifest ghi hash tất cả file Python, tham số, seed, phiên bản thư viện. SQLite WAL + synchronous FULL commit từng support và từng case. Khi mất điện/Ctrl+C, chạy lại đúng lệnh, không xóa WAL; phần đang giải chưa commit có thể phải tính lại. Nếu thay code, solver, budget, seed, dùng output mới. Checkpoint `?` được lưu, không tự thử lại bằng cùng manifest; dùng lần chạy riêng để phân tích unknown. Không dùng các thư mục results lịch sử cho lần chạy mới. `export_extended.py` xuất CSV kể cả khi chưa hết stage. Lưu `environment.txt`, cấu hình CPU/RAM/OS và log terminal. Gửi lại toàn bộ `runs/` (dừng tiến trình trước khi nén), không chỉ CSV. Cột trống nghĩa là chưa có cận hoặc nhánh không chạy, không phải 0. Audit kiểm chứng floating-point, chưa có interval arithmetic.

## 5. Trạng thái kiểm thử giao gói
CP1 chạy SciPy trên hai cấu hình; cả enumeration và cuts khớp 6/6 dimension. Audit kiểm 102 và 143 cặp F/I tương ứng; không mâu thuẫn. Đã chạy lại đúng lệnh kiểm tra resume. CSV trong `results/v4_pilot/extended.csv`. CP2 trở đi chưa chạy đầy đủ. Môi trường giao gói thiếu CVXPY/Clarabel, không xác nhận nhánh solver độc lập/shared bằng thực thi. Mô hình normalized geometric ULA, không phải 3GPP calibrated. Paper giữ nguyên V3.1, chưa đưa kết quả pilot V4 hoặc kết quả dự kiến vào abstract. Kết quả đủ giao NCS chạy, chưa đủ kết luận TWC.
