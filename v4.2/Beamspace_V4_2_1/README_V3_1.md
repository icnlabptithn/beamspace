# V3 – Joint Beamspace Dimension (30-11-2026)

## 1. Mục tiêu và phạm vi
Bản thảo sơ bộ IEEE TWC và framework độc lập với IJCS. Nghiên cứu số tọa độ DFT tối thiểu cho communication (C), sensing (S) và joint ISAC (J), cùng Delta = dJ - max(dC,dS). Giữ mô hình mainfix.tex: một luồng sensing riêng, một steering vector coherent, các luồng độc lập, perfect CSI, công suất từng AP. Không sử dụng lại Layer I/II, ADMM, MMW, rank-one recovery hoặc quantum proxy. Số beam là số tọa độ thiết kế, không mặc nhiên là số RF chain. Không tuyên bố radar detection/CRB.

## 2. Cài đặt (Windows PowerShell hoặc Linux)
Giải nén vào thư mục riêng; mở terminal tại thư mục Beamspace_V3. Python 3.11–3.13 được khuyến nghị. Môi trường đã chạy: xem manifest của smoke test.

```powershell
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux/macOS thay bằng: source .venv/bin/activate
python -m pip install -r requirements.txt
```

NumPy/SciPy là bắt buộc. Cài thêm `python -m pip install cvxpy clarabel` cho đối chứng SOCP độc lập. Không chạy song song hai tiến trình vào cùng output directory. Trên Windows nếu Activation bị chặn, gọi `.\.venv\Scripts\python.exe` trực tiếp. Không cần GPU.

## 3. Checkpoints khoa học và lệnh chạy
Tất cả lệnh từ thư mục gốc. Các output mới để trong `runs/`, giữ nguyên `results/` đã cung cấp. Dùng `--backend scipy` để tái hiện thử nghiệm đã chạy; dùng `clarabel` để kiểm chứng độc lập. SLSQP chỉ tìm ứng viên primal/dual, trạng thái solver không được coi là bằng chứng không khả thi. Clarabel chưa chạy trong môi trường giao gói.

| CP | Thực nghiệm | Tiêu chí GO/NO-GO | Đã thực hiện |
|---|---|---|---|
| CP0 | Định lý một AP | 6 họ cấu hình và 144 ULA đúng công thức; 129/144 penalty dương | GO |
| CP1 | Hai AP, 4 tọa độ | 6/6 dimension trùng giữa enumeration và cuts; audit không lỗi; restart không chạy lại case | GO ban đầu |
| CP2 | Oracle độc lập Clarabel | Đối chiếu toàn bộ 6 dimension smoke; không có F/I mâu thuẫn; kiểm tra nghiệm | Chưa chạy |
| CP3 | Cấu hình nhỏ, 2 AP, 3/4 anten | Không có interval mâu thuẫn giữa hai phương pháp; theo dõi tỷ lệ closed và unknown | Chưa chạy |
| CP4 | Scale-up | Báo cáo LB/UB, số lần gọi oracle, số case F/I/?; không kết luận nhanh hơn khi chưa có runtime công bằng | Chưa chạy |
| CP5 | Holdout | Seed độc lập; không chỉnh thuật toán/ngưỡng dựa trên holdout; xác nhận penalty và các cận | Chưa chạy |

### CP0 – Kiểm tra giải tích
```bash
python code/analytic_v2.py
```
Kết quả viết `code/results.csv`. Đối chiếu `results/analytic_reproduced.csv`. Đây là lưới xác định, không phải Monte Carlo. Ngưỡng sensing của CP0 là tỷ lệ của joint full-support ceiling.

### CP1 – Smoke và kiểm tra restart
```bash
python code/run.py --stage smoke --method enumerate --backend scipy --out runs/cp1_enum
python code/run.py --stage smoke --method cuts --backend scipy --out runs/cp1_cuts
python code/audit.py runs/cp1_enum runs/cp1_cuts
python code/run.py --stage smoke --method cuts --backend scipy --out runs/cp1_cuts
```
Lệnh cuối phải bỏ qua hai case đã commit; không tạo thêm record. Kết quả mong đợi: (2,2,3) và (1,2,2); penalty 1 và 0. Mỗi trường hợp tính lần lượt C,S,J.

### CP2 – Kiểm chứng SOCP bằng bộ giải độc lập
```bash
python code/run.py --stage smoke --method enumerate --backend clarabel --out runs/cp2_clarabel
python code/audit.py runs/cp1_enum runs/cp2_clarabel
```
Nếu nghiệm chưa được xác nhận ở ngưỡng, ghi unknown thay vì ép kết quả. Không tăng tolerance để làm đẹp số liệu. Kiểm tra norm, SINR, sensing và residual. Audit sử dụng công thức tách nón độc lập với bộ giải primal, nhưng chưa phải kiểm chứng số học khoảng.

### CP3 – Thử nghiệm cấu hình nhỏ
Chạy pilot 1 seed trước, sau đó mới chạy mặc định 5 seed. Mặc định 48 cấu hình tham số x 5 seed = 240 case. Mỗi case có ba bài toán. Với N=8, có tối đa 255 support khác rỗng. `--limit 300` đủ cho enumeration không kể bước tìm incumbent.
```bash
python code/run.py --stage small --seeds 1 --method enumerate --backend clarabel --limit 300 --out runs/cp3_pilot_enum
python code/run.py --stage small --seeds 1 --method cuts --backend clarabel --limit 300 --out runs/cp3_pilot_cuts
python code/audit.py runs/cp3_pilot_enum runs/cp3_pilot_cuts
python code/run.py --stage small --method enumerate --backend clarabel --limit 300 --out runs/cp3_enum
python code/run.py --stage small --method cuts --backend clarabel --limit 300 --out runs/cp3_cuts
python code/audit.py runs/cp3_enum runs/cp3_cuts
```
Mục tiêu đề xuất: 100% không mâu thuẫn witness/cut; ít nhất 95% dimension trên cấu hình nhỏ được đóng khoảng (ghi rõ mẫu số và full-infeasible). Nếu không đạt, dừng scale-up, điều tra các case unknown. Không loại bỏ case khó khỏi thống kê.

### CP4 – Scale-up
48 cấu hình x 30 seed = 1440 case; N tổng 16–64. Đây là khối thử nghiệm lớn, nên thử `--seeds 1` ở thư mục riêng trước. Mỗi MILP có giới hạn 30 giây, `--limit` giới hạn số vòng master, không phải tổng thời gian. Không chạy brute force toàn bộ ở N lớn.
```bash
python code/run.py --stage scale --seeds 1 --backend clarabel --method cuts --limit 30 --out runs/cp4_pilot
python code/run.py --stage scale --backend clarabel --method cuts --limit 100 --out runs/cp4_scale
python code/audit.py runs/cp4_scale
```
Đối chứng energy-ranked support (global top-k) và backward pruning được tích hợp. Fixed per-AP top-K, interference-aware selection và ablation không dùng cuts cần bổ sung trước khi nộp TWC. Không dùng thời gian resume để so sánh wall-clock.

### CP5 – Holdout
```bash
python code/run.py --stage holdout --backend clarabel --method cuts --limit 100 --out runs/cp5_holdout
python code/audit.py runs/cp5_holdout
```
48 cấu hình x 50 seed = 2400 case. Seed holdout bắt đầu từ 100000, khác các CP trước (1000). Các cấu hình trong cùng stage sử dụng cùng seed để đối chiếu paired. Cố định toàn bộ code và cấu hình trước khi chạy holdout. Mô hình hiện tại là normalized geometric ULA (grid, half-grid, mixed diffuse component), không phải 3GPP calibrated channel; grid/half là góc lượng tử hóa có chủ đích, mixed sử dụng góc hình học. Sensing steering chuẩn hóa, ngưỡng CP1–5 là tỷ lệ sensing-only ceiling, không phải joint ceiling. Cần bổ sung ngưỡng tuyệt đối chung trước khi kết luận scaling.

## 4. Checkpoint kỹ thuật / phục hồi
- `manifest.json`: khóa cấu hình, seed, phiên bản code (SHA256), NumPy/SciPy, backend và tolerance. Nếu thay code hoặc tham số, dùng thư mục output mới. Không sửa manifest bằng tay. Lưu thêm `pip freeze > runs/environment.txt` cho nghiên cứu sinh.
- `checkpoint.sqlite`: SQLite WAL, synchronous FULL. Mỗi support được commit ngay sau giải, lưu trạng thái F/I/? và nghiệm primal hoặc hệ số chứng nhận đối ngẫu. Mỗi case hoàn thành được commit riêng. Mất điện giữa case chỉ làm mất phép giải chưa commit; chạy lại cùng lệnh sẽ dùng lại support đã lưu, tái dựng master từ cuts và bỏ qua case đã hoàn tất. Không đổi `--limit` trong cùng output; dùng thư mục mới nếu muốn chạy thêm ngân sách.
- `summary.json`: tổng hợp sau khi hoàn thành stage. Nếu gián đoạn giữa stage, dữ liệu đã commit vẫn nằm trong SQLite. `python code/export.py runs/cp3_cuts` xuất CSV kể cả khi chưa hoàn tất stage.
- Dừng bằng Ctrl+C. Chạy lại đúng lệnh. Khi sao lưu giữa quá trình, dừng tiến trình trước; sao chép cả thư mục bao gồm .sqlite, -wal, -shm nếu tồn tại. Không xóa WAL thủ công.
- Trạng thái F: nghiệm beamforming qua kiểm tra vật lý với relative tolerance 2e-7. I: chứng nhận tách nón dương vượt guard 2e-6 (hoặc support rỗng). ?: chưa xác định, không bị loại khỏi master. Closed chỉ là chứng nhận số học floating point, không phải proof exact arithmetic. Phải báo cáo cả full_infeasible và unknown.
- Số lần gọi oracle mới và thời gian là của lần thực thi hiện tại; thời gian từng support lưu trong SQLite. Runtime benchmark cần fresh directory, cùng máy, cùng solver và ngân sách, không tái dùng cache.

## 5. Dữ liệu cần gửi lại
Nén toàn bộ `runs/` của CP1–CP5 (bao gồm manifest, SQLite, CSV, log), `pip freeze`, các ghi chú lỗi và cấu hình máy. Không chỉ gửi biểu đồ. Các chỉ tiêu: dC/dS/dJ LB/UB; Delta interval; full-state; tỷ lệ đóng khoảng; năng lượng baseline; oracle calls; thời gian; số chứng nhận sai trong audit. Không gán 0 cho penalty khi full joint infeasible. Các tỷ lệ theo trường hợp phải ghi mẫu số. Nếu CP3 thất bại, gửi ngay CP3 pilot và log.

## 6. Bản thảo
`paper/main.tex`, `paper/references.bib`, `paper/main.pdf` là bản sơ bộ IEEEtran. Upload hai file nguồn lên Overleaf; nếu dùng main.bbl đi kèm thì có thể build offline. Tên tác giả tạm lấy từ bản gốc, cần xác nhận. Related Work chưa hoàn chỉnh; tài liệu nền kế thừa từ TWC_refs.bib, chưa xác minh lại metadata độc lập. Cần thêm các bài beam selection/RF chain, sparse optimization, certified subspace năm 2025–2026 và khai báo IJCS đang phản biện. Không đưa kết quả chưa chạy vào abstract. Không thêm grant nếu chưa xác nhận.
