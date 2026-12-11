# Đợt thực nghiệm NEW — IRMFBFM nới lỏng trên FF48/FF100

Đặc tả: `KE_HOACH_THUC_NGHIEM_NEW.md`. Tiến độ: `docs/PROGRESS.md`. Cấu hình: `configs/experiment.json` (hiện là bản nháp chờ duyệt GĐ1).

Lệnh (chạy từ gốc repository):

```bash
.venv/bin/python -B new/src/build_input_manifest.py   # manifest dữ liệu chỉ đọc
```

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m new.src.pilot --run-id <mới>   # pilot W01
.venv/bin/python -B -m unittest discover -s new/tests -t . -v                                                    # test đợt NEW
```
