# beamspace

Project chạy bộ mã nghiên cứu Beamspace V4. Mã nguồn gốc được giữ trong
`Beamspace_V4/`; project này chỉ bổ sung môi trường và các lệnh chạy thống nhất.

## Bắt đầu nhanh

Yêu cầu Python 3.11 hoặc 3.12 và môi trường Linux/macOS:

```bash
make setup
make check-env
make run
```

`make run` chạy kiểm chứng giải tích nhanh và ghi lại
`Beamspace_V4/code/results.csv`.

Chạy smoke test của pipeline tối ưu:

```bash
make smoke
```

Kết quả mới nằm ở `Beamspace_V4/runs/smoke`. Checkpoint được lưu bằng SQLite,
vì vậy có thể chạy lại đúng lệnh để tiếp tục.

## Chạy thí nghiệm đầy đủ

Kích hoạt môi trường rồi làm theo các checkpoint CP0–CP5 trong
`Beamspace_V4/README.md`:

```bash
source .venv/bin/activate
cd Beamspace_V4
python code/extended.py --stage pilot --backend clarabel --method enumerate --limit 30 --out runs/cp2
```

Không dùng chung một thư mục output cho hai tiến trình và không tiếp tục các
checkpoint lịch sử trong `Beamspace_V4/results` bằng phiên bản code hiện tại.
