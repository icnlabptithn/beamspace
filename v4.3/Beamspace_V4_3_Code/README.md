# Beamspace V4.3 — Final Evidence and Publication Package

Bài báo: **Beamspace Dimension Requirements for Dedicated and Shared Sensing in Cell-Free ISAC Systems**.

## 1. Mục tiêu và các nguyên tắc

V4.3 kế thừa V4.2.1, giữ nguyên các file CSV nguồn, các tham số, generator, dedicated SOCP và shared SDP/rank reduction. Bản thảo đã cập nhật kết quả thực tế; không đưa số liệu CP7 chưa chạy vào abstract/conclusion. Không chạy lại 3.200 case chỉ để ghép 86 case refinement. Hai khoảng joint còn mở [8,9] và [50,51] được giữ nguyên. Chứng nhận là số học có guard, không phải interval arithmetic. Shared = tính illumination từ tất cả luồng; luồng sensing chuyên dụng vẫn được phép tồn tại. Không đồng nhất dimension với số RF chain.

Gói code độc lập này không chứa manuscript, PDF bài báo hoặc LaTeX nguồn. Giữ dữ liệu CSV/JSON lịch sử cần thiết cho CP7. Các script publication.py và latex_tables.py tự tạo paper/figures và paper/tables khi chạy; đây chỉ là đầu ra phục vụ bài báo. Không cần Overleaf hoặc LaTeX để chạy code.

## 2. Môi trường và cách chạy

Giải nén vào thư mục riêng. Đứng ở thư mục chứa `code/` và `requirements.txt`. Dùng môi trường đã chạy V4.2.1, hoặc tạo môi trường mới (Python 3.10–3.12 đề xuất):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip freeze > environment.txt
python -c "import numpy, scipy, cvxpy, clarabel, matplotlib; print(numpy.__version__, scipy.__version__, cvxpy.__version__, clarabel.__version__)"
```

Không thay đổi code sau khi tạo checkpoint. Trước các phép chạy solver:

```text
python code/test_regression.py
python code/test_shared.py
python code/test_cp7.py
python code/check_shared_solver.py
```

GO khi tất cả pass (check_shared_solver cần Clarabel). V4.3 đã chạy các unit test không cần Clarabel và một timing smoke SciPy. Chưa kiểm chứng tích hợp Clarabel ở môi trường tạo gói này; cần nghiên cứu sinh thực hiện bước trên.

## 3. CP7.1, CP7.2, CP7.4, CP7.7 — Không cần chạy solver

```text
python code/publication.py
python code/latex_tables.py
```

Đã thực thi trong V4.3. `publication.py` kiểm tra ID/seed/cấu hình/ngưỡng, ghép theo giao của các khoảng cũ và mới (không chép đè dữ liệu gốc), tái tính penalty và bootstrap 1.000 lần theo cụm seed (rng 430). Các baseline và runtime lịch sử vẫn thuộc V4.1; thời gian refinement ở cột riêng. Chỉ số paired dùng chung các case F và dimension đã đóng ở cả hai kiến trúc. Đối chiếu 240 case exhaustive với cuts về C/S/J state và hai cận. Kiểm tra phạm vi dimension, trạng thái, quan hệ d_Sh <= d_D khi đã đóng. File hash nguồn trong `publication/source_hashes.json`.

Các file:
- `publication/holdout_master.csv`: 3.200 case, lịch sử và provenance refinement.
- `publication/statistics.json`: point estimate và 95% percentile seed-cluster bootstrap CI; giữ denominator và số case.
- `publication/alignment.csv`, `alignment_bins.json`: max/mean squared normalized inner products, squared projection of target onto channel span. Dùng full channel H, không dùng các support chưa có gốc. Đây là association mô tả, không phải causal test.
- `paper/figures/*.pdf`, `paper/tables/*.tex`: 3 hình và 2 bảng sinh trực tiếp từ dữ liệu.

GO: 3.200 case; 2.473 joint feasible; 2.471 closed; 2.395 positive lower penalty; 480 paired, 348 D-F, 461 Sh-F, 348 common F; 240/240 exact benchmark khớp. Nếu mismatch, dừng và báo cáo. Không sửa CSV để vượt assertion.

## 4. CP7.3 — Audit dữ liệu gốc (bắt buộc trước nộp)

Gói scientific results của NCS không chứa full experiment DB. Không thể tái tạo nghiệm primal/dual từ CSV tổng hợp. Copy nguyên thư mục output V4.1/V4.2.1 trên máy NCS sang `original_runs/` hoặc dùng đường dẫn thực của máy. Đóng chương trình đang ghi SQLite trước khi copy; dùng SQLite backup hoặc giữ file WAL/SHM nếu còn.

```text
python code/cp7_audit.py original_runs/cp5 original_runs/cp6_gap original_runs/cp6_shared_v421 original_runs/cp6_enum original_runs/cp6_shadowed --out publication/full_certificate_audit.json
```

Chỉnh đường dẫn folder nếu thực tế khác. Script kiểm tra signature manifest, integrity_check, sự tồn tại của incumbent witness tương ứng, rồi kiểm tra lại nghiệm F và I, dual cone, global cuts trên các witness đã lưu. Trạng thái missing_source trả exit code 2. Nếu audit lỗi assert, giữ nguyên dữ liệu, gửi traceback. Không chỉnh manifest/hashes. Không coi audit này là replay toàn bộ tree MILP hoặc chứng minh số học chính xác. Kiểm tra pilot đã có: 51 supports, 102 cặp F/I, pass. Nếu không tìm lại SQLite, cần tái chạy ít nhất các case cực trị, small exact và representative holdout, và mô tả hạn chế audit trong manuscript; không tuyên bố đã audit đầy đủ.

## 5. CP7.5 — Runtime đối chứng công bằng

Chạy lại đúng 62 case từ timing V4.2.1, gồm cả ba baseline và proposed. Không so sánh runtime mới với runtime cũ trên máy khác. Mỗi method bắt đầu với cache độc lập; proposed dùng SQLite in-memory riêng trong phép đo. Không chạy các job khác cùng lúc. Ghi CPU, RAM, OS, số thread, phiên bản NumPy/SciPy/CVXPY/Clarabel, giới hạn search, và tải nền vào `machine.txt`.

```text
python code/benchmark_baselines.py --backend clarabel --case-list evidence_v421/runs/cp6_baseline_timing/baseline_timing.csv --limit 100 --out runs/cp7_timing
python code/cp7_report.py --timing runs/cp7_timing/baseline_timing.csv
```

GO: 62 ID, 4 methods, 248 rows; `publication/cp7_timing_summary.csv` chỉ tổng hợp các ID đủ bốn method. Không tuyên bố proposed nhanh hơn nếu số liệu không hỗ trợ. Báo cáo cardinality, oracle calls, runtime và ngân sách giới hạn. Lệnh chạy thử SciPy 1 case đã thực hiện trong gói V4.3 đầy đủ; checkpoint thử nghiệm không kèm gói code riêng, và không phải bằng chứng timing chính thức.

## 6. CP7.6 — Shared sensing quy mô lớn (ưu tiên cao)

Chọn trước 128 case không phụ thuộc vào outcome: 64 nhóm cấu hình CP5 x 2 seed luân phiên theo index nhóm (tổng 50 seed gốc), gồm cả dedicated-infeasible. Cùng kênh, SINR, eta và AP power cho hai kiến trúc. Không chỉ chọn các case dedicated-F. File lựa chọn `publication/cp7_large_selection.csv` đã sinh. Bốn pilot đại diện theo nhóm 16–64 tọa độ.

### CP7.6a: pilot

```text
python code/cp7_select.py --pilot
```

Sao chép nguyên lệnh Python được in ra, hoặc mở `publication/cp7_large_pilot_command.txt`. Chạy tại thư mục gốc. Sau đó:

```text
python code/export_extended.py runs/cp7_large
python code/cp7_audit.py runs/cp7_large --out publication/cp7_large_pilot_audit.json
python code/cp7_report.py --large runs/cp7_large/extended.csv
```

GO: 4 ID hoàn thành, không crash, F/I có witness phù hợp, không có D-F/Sh-I, khoảng không mâu thuẫn. Unknown không được xem là I. Nếu có unknown thì giữ trạng thái, kiểm tra solver và báo cáo. SDP full support N=64 có thể rất tốn RAM/thời gian; nếu không chạy được, gửi traceback, thông tin máy và checkpoint. Không tăng đồng loạt budget trước khi kiểm tra pilot.

### CP7.6b: toàn bộ 128 case

```text
python code/cp7_select.py
```

Chạy nguyên lệnh được in ra (hoặc lấy `publication/cp7_large_command.txt`). Dùng **cùng** `--limit 100` và `--out runs/cp7_large` để tự tiếp tục bốn case pilot. Không chạy stage holdout_shared mà bỏ các `--case` vì sẽ kích hoạt cả 3.200 case. Khi hoàn thành:

```text
python code/export_extended.py runs/cp7_large
python code/cp7_audit.py runs/cp7_large --out publication/cp7_large_audit.json
python code/cp7_report.py --large runs/cp7_large/extended.csv
```

`shared_search.py` dùng lower bound max(L_C,L_S), incumbent shared/dedicated witness, union/energy initialization, pruning, MILP downward exclusion từ support I. Search-only no-good cho unknown không được nâng LB vượt cardinality unresolved nhỏ nhất. `--limit` là giới hạn số support shared phân biệt được truy vấn trong một case (dedicated search có giới hạn riêng); không phải giới hạn thời gian. Không gọi exhaustive N=64. Kết quả cho phép khoảng mở và unknown, không ép closure. Phương pháp large shared mới đã test bằng oracle đơn điệu mô phỏng; chưa chạy SDP lớn. `publication/cp7_large_stats.json` báo completed/expected, missing, các khoảng và paired summary. CI của sample phân tầng này chỉ mô tả variability theo seed; không phải population probability.

GO: 128 ID, mọi case có trạng thái F/I/?, không mâu thuẫn, xuất đủ interval. Báo tỷ lệ closed riêng D/Sh; chỉ báo exact paired dimension reduction trên cặp F và đóng cả hai khoảng; cần ghi denominator, không loại unknown ngầm. Nếu khoảng chưa đóng, báo LB/UB và số lượng, không ép số liệu đẹp.

## 7. Checkpoint và nghiệm thu

| CP | Nội dung | Trạng thái lúc giao | File gửi lại |
|---|---|---|---|
| CP7.0 | Unit test và Clarabel integration | Unit pass; Clarabel chờ | stdout/log, environment.txt |
| CP7.1 | Freeze holdout master | Đã chạy | holdout_master.csv, source_hashes.json |
| CP7.2 | Bootstrap CI | Đã chạy | statistics.json |
| CP7.3 | Full source audit | Chờ DB gốc | full_certificate_audit.json, DB/manifest |
| CP7.4 | Alignment analysis | Đã chạy (descriptive) | alignment.csv, alignment_bins.json |
| CP7.5 | Four-method timing | Smoke SciPy pass; 62 case chờ | runs/cp7_timing, machine.txt, cp7_timing_summary.csv |
| CP7.6a | Four-case large shared pilot | Chờ Clarabel | runs/cp7_large, audit JSON |
| CP7.6b | 128-case large shared | Chờ | runs/cp7_large, cp7_large_stats.json |
| CP7.7 | Publication tables/figures and paper | Đã tạo từ kết quả hiện có | paper/figures/, paper/tables/, publication/ |

Solver runs lưu SQLite theo support và case, commit từng lần. Nếu gián đoạn: chạy lại đúng lệnh, cùng output, môi trường và code; không xóa manifest hoặc sửa hash. Nếu đổi code/budget/solver, dùng folder mới. Audit file nguồn cũ ở chế độ riêng, không dùng chúng làm checkpoint V4.3. Timing checkpoint lưu từng method. `export_extended.py` có thể xuất CSV giữa chừng từ SQLite; chỉ báo cáo các case hoàn thành. Khi gửi kết quả, đóng hết solver processes, nén toàn bộ `runs/`, `publication/`, logs, môi trường và các DB/manifest gốc có thể chia sẻ. Không gửi chỉ CSV.

## 8. Hướng hoàn thiện manuscript

C1: Extremal dimension limits và hai closed-form illumination ceilings. C2: Dedicated global cuts, shared exact fixed-support reformulation (không tuyên bố generic rank reduction là mới). C3: Paired architecture dependence, residual shared penalty và alignment association. Kết quả hiện có đã tích hợp; CP7.5/7.6 chỉ cập nhật sau nghiệm thu. Hai khoảng joint còn mở không cần ép đóng. Trước nộp: audit full DB, kiểm tra large shared, kiểm tra metadata tham khảo, xác nhận tác giả/affiliation/tài trợ, khai báo IJCS liên quan. Không suy diễn detection/CRB từ illumination. Không tuyên bố shared scalability hay runtime superiority khi chưa có kết quả.
