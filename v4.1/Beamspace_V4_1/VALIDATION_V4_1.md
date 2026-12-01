# V4.1 — Báo cáo sửa lỗi và kiểm thử

Nguồn: Beamspace_V4_NCS.zip và Beamspace_V4_Results.zip. Giữ nguyên paper V3.1 và dữ liệu lịch sử.

## Sửa lỗi
- Đồng nhất schema full_infeasible; support, delta và margin không xác định để null.
- Không gọi baseline khi joint full I. Kiểm tra union vẫn được giữ để thống kê nếu hai bài toán riêng khả thi.
- Shared: nếu C hoặc S full I, shared cũng I theo tính chất chiếu/gộp luồng đã mô tả trong README. Không dùng dedicated I để suy ra shared I.
- SolverError/ứng viên không hữu hạn không được xem là chứng nhận I.
- Unknown: no-good cut chỉ dùng tìm kiếm; cận dưới được chặn bởi kích thước unknown nhỏ nhất. Kiểm tra unit test bằng oracle giả lập; không phải chứng minh độ chặt trên kênh vật lý.
- Xuất witness margin và so sánh CSV lịch sử. Lọc case không đổi manifest.

## Kiểm thử thực tế (Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0)
CP1: 6/6 dimension; 143 + 102 cặp F/I, không mâu thuẫn. Resume chạy lại không sinh case mới.
CP1-R: 6 case, 74 support F, 114 I, 0 unknown; 610 cặp F/I audit đạt. 3 case trùng dữ liệu V4, không sai khác ở các trường được kiểm tra. Hai case 0025-1002 và 0026-1002 ghi C/S/J = I/F/I, không crash. Case 0000-1000 có delta=1, witness margin=0.460081. Case 0039-1009 delta=4, margin=0.00207142. Đây là các case chọn để kiểm tra, không phải mẫu thống kê độc lập.

CSV V4: 252 case, 202 joint F, 50 joint I dù C/S riêng F; 145/202 penalty dương, 33/202 mọi union support tối thiểu thất bại. Các con số này là thống kê từ CSV lịch sử, không phải kết quả chạy lại đủ 252 case.

CVXPY/Clarabel không có và pip không truy cập mạng. CP2 V4.1, toàn bộ 400 case và shared covariance solver chưa chạy. Không tuyên bố đã hoàn tất CP2-A. Xem README để thực hiện.
