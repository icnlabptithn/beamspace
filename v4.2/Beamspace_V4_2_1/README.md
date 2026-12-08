# V4.2.1 — CP6.2 complex dtype hotfix (07/12/2026)

**Đọc trước khi chạy:** Lỗi tại `0000-1000`, support `[0]`, do covariance sensing thực và residual phức. `recover()` nay chuẩn hóa Q, H, a, R sang complex128, giữ nguyên phần ảo. Không thay đổi mô hình, seed, tolerance hay solver. Các file validation cũ là kết quả V4.2 lịch sử, không phải kết quả Clarabel V4.2.1.

1. Giải nén vào thư mục riêng, dùng môi trường Python cũ. Không xóa checkpoint V4.2 (6 case hoàn thành, 23 support của case lỗi theo báo cáo).
2. Chạy `python code/test_shared.py`, `python code/test_regression.py`, `python code/analytic_shared.py`, `python code/check_shared_solver.py`.
3. Chạy đúng case lỗi trước:

```bash
python code/extended.py --stage shared --backend clarabel --method cuts --seeds 10 --limit 100 --out runs/cp6_shared_v421 --case 0000-1000
python code/audit.py runs/cp6_shared_v421
python code/export_extended.py runs/cp6_shared_v421
```

GO: không có casting exception; có một case hoàn chỉnh trong CSV; audit đạt. Không ép case phải F hay I.
4. Chạy lại sáu case CP6.3 bằng lệnh tại mục 4 bên dưới (cùng output mới). So sánh với sáu case cũ; điều tra mọi khác biệt F/I hoặc khoảng dimension. GO: 7 case phân biệt đã hoàn tất, audit đạt.
5. Chạy CP6.2 tại mục 5 bên dưới, bỏ `--case`, giữ nguyên output và tham số. Tự tiếp tục 473 case còn lại. GO: đủ 480 case (48 cấu hình × 10 seed), không trùng ID, audit đạt; báo cáo unknown riêng.
6. Gửi toàn bộ `runs/cp6_shared_v421/` (manifest, SQLite, CSV, JSON, log, môi trường). Không sửa hash manifest cũ hoặc nhập CSV thành checkpoint.

**Kiểm chứng tại nơi đóng gói:** 100 PSD tests gốc + 120 mixed/real/zero covariance tests + 1 tái hiện dtype singleton bằng covariance giả lập trên kênh đúng seed; regression tests và compileall đạt. Chưa có CVXPY/Clarabel tại nơi đóng gói nên chưa chạy solver case 0000-1000 đầy đủ hay 480 case. Báo cáo CP6.0/CP6.3 trước sửa là do nghiên cứu sinh cung cấp, chưa audit DB độc lập vì ZIP lỗi chỉ gồm log và báo cáo.

---

# Beamspace V4.2 — Hướng dẫn nghiên cứu sinh
Ngày 05/12/2026. Bản chuẩn là V4.1 và paper V3.1. Mục tiêu: kiểm chứng sự phụ thuộc của minimum beamspace dimension vào kiến trúc dedicated/shared sensing; không chạy lại đại trà 6.522 dòng CSV lịch sử. `historical_csv/runs` là dữ liệu V4.1 nguyên bản, không phải checkpoint. Các kết quả mới chỉ ghép theo case ID và cấu hình sau khi đối chiếu. Không ghi đè dữ liệu gốc. Không dùng lại số liệu IJCS.

## 1. Sửa chính
- `shared_exact.py`: thay randomization bằng phép giảm hạng xác định cho một mục tiêu, một người dùng/luồng, perfect CSI, một sensing stream, coherent single-vector illumination, per-AP power, không SIC sensing. SDP common margin trên cùng support; nghiệm primal được kiểm tra trực tiếp; dual PSD được sửa bằng dịch đường chéo và kiểm chứng trước khi gán I. Không coi objective solver hoặc solver status là chứng nhận. Tolerance TOL=2e-7, GUARD=2e-6 như V4.1. Đây là chứng nhận số học, không phải interval arithmetic.
- `extended.py`: duyệt toàn bộ support nhỏ hơn incumbent trong nhánh shared, dùng LB riêng C/S; chỉ nâng LB khi loại hết support kích thước đó; không gán unknown là I. Không báo UB khi không có witness. Full support F có thể suy ra từ support con F. `export_extended.py` xuất shared_delta_lb/ub.
- `audit.py`: kiểm chứng shared dual PSD và witness vật lý; đối chiếu đơn điệu F/I. Audit không tự chứng minh toàn bộ MILP log hoặc tất cả phép loại trừ từ CSV.
- `analytic_shared.py`: định luật cho một user on-grid và một target; 150 cấu hình chạy độc lập, gồm phản ví dụ shared vẫn có penalty N-1. `check_shared_solver.py`: 6 ca Clarabel đối chứng giải tích; phải chạy trước CP6.2.
- `target_cases.py`: chọn đúng 6 case shared còn vướng, 86 case holdout joint gap, case cực trị. `paired_stats.py`: bootstrap theo seed, không coi các ngưỡng trên cùng seed là độc lập. `benchmark_baselines.py`: đo ba heuristic bằng cache lạnh; không mặc định nhanh hơn hay chậm hơn proposed. `shadowed` là sensitivity thêm shadowing 4 dB, không phải mô hình 3GPP đầy đủ.
- `paper/` giữ nguyên V3.1; chưa đưa kết quả shared mới vào bài. `THEORY_V4_2.md` chứa chứng minh mới và điều kiện áp dụng.

## 2. Cài đặt
Python 3.11/3.12, CPU. Mở PowerShell tại thư mục gốc.
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip freeze > environment.txt
python -c "import cvxpy; print(cvxpy.installed_solvers())"
```
Nếu đã có môi trường V4.1 hoạt động, dùng lại để bảo toàn phiên bản solver. Linux/macOS: `source .venv/bin/activate`. Ghi CPU, RAM, OS, số thread. Không cần GPU.

## 3. CP6.0 — bắt buộc
```bash
python code/test_regression.py
python code/test_shared.py
python code/analytic_shared.py
python code/check_shared_solver.py
```
GO: unit test PASS, 150 case giải tích, 6/6 ca Clarabel (3 F, 3 I), không lỗi. Nếu có lỗi, dừng và gửi traceback. 100 kiểm tra PSD ngẫu nhiên và 150 case giải tích đã chạy tại môi trường giao gói; 6 ca Clarabel chưa chạy vì thiếu CVXPY/Clarabel. Không bỏ checkpoint này.

## 4. CP6.3 trước CP6.2 — xử lý sáu case shared vướng
```bash
python code/target_cases.py shared
```
Sao chép lệnh do chương trình in ra (6 case; 5 full unknown + 1 khoảng mở). Lệnh đầy đủ:
```bash
python code/extended.py --stage shared --backend clarabel --method cuts --seeds 10 --limit 100 --out runs/cp6_shared_v421 --case 0018-1000 --case 0019-1000 --case 0021-1000 --case 0039-1000 --case 0043-1000 --case 0045-1000
python code/audit.py runs/cp6_shared_v421
python code/export_extended.py runs/cp6_shared_v421
```
GO: không có mâu thuẫn primal/dual, không có shared UB thiếu witness, không mâu thuẫn shared d <= dedicated d trên cùng trường hợp đã đóng. Mục tiêu xử lý hết unknown nhưng không ép kết luận; nếu còn ?, giữ nguyên và gửi DB. Sau đó bỏ `--case` để chạy cùng manifest.

## 5. CP6.2 — 480 case paired dedicated/shared
```bash
python code/extended.py --stage shared --backend clarabel --method cuts --seeds 10 --limit 100 --out runs/cp6_shared_v421
python code/audit.py runs/cp6_shared_v421
python code/export_extended.py runs/cp6_shared_v421
python code/paired_stats.py runs/cp6_shared_v421/extended.csv --out runs/cp6_shared_v421/paired_stats.json
python code/compare_v4.py historical_csv/runs/cp4_shared_pilot/extended.csv runs/cp6_shared_v421/extended.csv
```
48 cấu hình x 10 seed. Cùng channel, threshold, power cho cả hai kiến trúc. GO: đủ 480 dòng; 48 case dedicated lịch sử không mâu thuẫn; báo F/I/? riêng; xác định tỷ lệ shared penalty dương bằng LB>0, zero bằng UB=0; khoảng mở không gán zero. Báo CI bootstrap seed-level, không là xác suất tổng quát. Seed 1000 đã dùng ở pilot; 1001–1009 có thể trùng stage development khác, không gọi là holdout độc lập. Kiểm tra thêm bằng seed độc lập nếu dùng làm claim xác nhận.

## 6. CP6.1 — 240 case exhaustive đối chứng
```bash
python code/extended.py --stage small --backend clarabel --method enumerate --seeds 5 --limit 300 --out runs/cp6_enum
python code/audit.py runs/cp6_enum
python code/export_extended.py runs/cp6_enum
python code/compare_v4.py historical_csv/runs/cp3_cuts/extended.csv runs/cp6_enum/extended.csv
```
N<=8, 300 đủ cho toàn bộ 255 support không rỗng của N=8. GO: 240 matched, không mâu thuẫn F/I hoặc interval, >=95% joint feasible numerically closed. Muốn audit cross-method bằng witness, chạy cuts lại cùng cấu hình (hoặc audit DB V4.1 gốc bằng mã V4.1 trước khi so sánh CSV):
```bash
python code/extended.py --stage small --backend clarabel --method cuts --seeds 5 --limit 300 --out runs/cp6_cuts
python code/audit.py runs/cp6_enum runs/cp6_cuts
python code/export_extended.py runs/cp6_cuts
```
Enumeration kiểm chứng tìm support, không phải bộ giải SOCP khác. Với trường hợp bất đồng phải kiểm tra witness và chứng nhận gốc, không đổi tolerance.

## 7. CP6.4 — audit gốc CP5 (không chạy lại 3.200 case)
Tại thư mục V4.1 gốc trên máy NCS, chạy `python code/audit.py runs/cp5` và `python code/export_extended.py runs/cp5`. Giữ manifest, SQLite, log, environment. Không chép DB V4.1 vào output V4.2 hoặc tự sửa signature. Nếu DB thất lạc, báo rõ: CSV chỉ xác nhận thống kê; muốn audit witness phải chạy lại các case cần thiết. Case cực trị 0063-100026 cần ưu tiên:
```bash
python code/target_cases.py extreme
```
Thực hiện lệnh in ra rồi audit/export `runs/cp6_extreme`. Nếu dJ=58 và delta=52 không tái lập thì giữ khoảng mới và điều tra. Không mặc định kết quả cũ đúng.

## 8. CP6.5 — 86 gap case, không chạy lại holdout toàn bộ
```bash
python code/target_cases.py gap
```
Chạy lệnh được in ra, dùng limit=1000, chỉ 86 case, output `runs/cp6_gap`. Có thể chia danh sách --case thành nhiều lệnh chạy tuần tự với cùng output. Sau đó:
```bash
python code/audit.py runs/cp6_gap
python code/export_extended.py runs/cp6_gap
python code/compare_v4.py historical_csv/runs/cp5/extended.csv runs/cp6_gap/extended.csv
```
GO: interval giao nhau, không có sai khác cấu hình; ghi bao nhiêu gap đóng thêm và gap còn lại. Đây là targeted refinement, không phải holdout mới; không dùng runtime refined so sánh với runtime budget 100. Không thay thế CSV gốc; giữ cả hai phiên bản. Chỉ cập nhật cận với evidence đã audit.

## 9. CP6.6 — sensitivity channel (khuyến nghị)
```bash
python code/extended.py --stage shadowed --backend clarabel --method cuts --seeds 1 --limit 100 --out runs/cp6_shadowed_pilot
python code/audit.py runs/cp6_shadowed_pilot
python code/export_extended.py runs/cp6_shadowed_pilot
python code/extended.py --stage shadowed --backend clarabel --method cuts --seeds 5 --limit 100 --out runs/cp6_shadowed
python code/audit.py runs/cp6_shadowed
python code/export_extended.py runs/cp6_shadowed
python code/paired_stats.py runs/cp6_shadowed/extended.csv --out runs/cp6_shadowed/paired_stats.json
```
4 dB shadowing độc lập theo AP/link, vẫn dùng suy hao hình học chuẩn hóa và sensing steering chuẩn hóa; không khẳng định radar range/CRB/detection hoặc 3GPP calibration. 48 pilot, 240 full. Đây là nhánh sensitivity mới, không ghép trực tiếp vào holdout V4.1.

## 10. CP6.7 — baseline timing (khuyến nghị)
```bash
python code/benchmark_baselines.py --backend clarabel --max-cases 64 --out runs/cp6_baseline_timing
```
Chọn case joint feasible đầu tiên trong từng cấu hình holdout (tối đa 64). Ba heuristic chạy độc lập, không chia sẻ cache. Lưu baseline_timing.csv và SQLite. Đây là thời gian heuristic; nếu muốn kết luận tốc độ tương đối, cần chạy proposed cold trên đúng tập case, cùng phần cứng, đo riêng thời gian search và lặp lại. Không dùng elapsed từ chạy resume. Nếu mất điện giữa một baseline, baseline đó sẽ chạy lại.

## 11. CP6.8 — thống kê bài báo
```bash
python code/paired_stats.py historical_csv/runs/cp5/extended.csv --out runs/cp5_historical_stats.json
python code/paired_stats.py runs/cp6_shared_v421/extended.csv --out runs/cp6_shared_v421/paired_stats.json
```
Bootstrap 1.000 lần theo seed, báo point estimate và percentile CI 95%; các nhóm dùng seed tương ứng, không coi case trong nhóm là IID. Với holdout không có shared, trường shared phải là null. Nếu tất cả support tối thiểu riêng chưa phân loại xong thì không báo all-union failure. Kết quả so sánh paired exact chỉ trên case cả hai dimension đã đóng; báo denominator riêng. Với shared feasible mà C/S interval chưa đủ, penalty để trống.

## 12. Checkpoint kỹ thuật và bàn giao
Mỗi output có `manifest.json` (hash code, configs, seed, solver versions), `checkpoint.sqlite` (support, primal witness, dual certificate, cases), `summary.json`, `extended.csv`. SQLite WAL commit từng support/case. Chạy lại cùng lệnh, output và phiên bản để resume. Khi đổi code, seed, budget hoặc solver, dùng output mới. Không chỉnh manifest để ép resume. Nếu chạy song song dùng thư mục khác nhau. Export CSV giữa chừng được; dừng tiến trình trước khi nén DB/WAL. Gửi **toàn bộ runs**, audit log, environment.txt, CPU/RAM/OS, các file CSV/JSON; không chỉ gửi CSV. Gửi riêng DB V4.1 gốc nếu có. Kết quả mới không thay cho lịch sử khi chưa audit.

## 13. Trạng thái giao gói
Đã chạy 100 random PSD checks, 150 analytic cases, regression, SciPy pilot enum/cuts (6/6 dimension, 245 cặp F/I). Chưa chạy CVXPY/Clarabel trong môi trường giao gói, chưa chạy 480 shared, 240 enum, 86 gap, shadowed hoặc timing đầy đủ. `validation/` là log thực thi cục bộ; không tiếp tục từ các DB thử cũ. Code không cam kết đóng tất cả gap hay shared penalty bằng 0. Paper V3.1 chưa được sửa. Các chứng nhận số học vẫn có tolerance/guard; đây không phải chứng minh máy tính bằng số học chính xác.
