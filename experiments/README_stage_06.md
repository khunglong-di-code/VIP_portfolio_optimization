# Giai đoạn 6 — FF48 toàn kỳ: tái lập và resume

Môi trường: `.venv` (Python 3.12), gồm numpy, pandas, scipy, cvxpy (CLARABEL), openpyxl và matplotlib. BLAS chạy 1 luồng; runner tự đặt biến môi trường.

## Chạy mới

```bash
.venv/bin/python -B -m unittest discover -s tests -v
.venv/bin/python -B -m experiments.portfolio_stage6 --run-id stage06_ff48_<ngày>
.venv/bin/python -B -m experiments.analyze_stage6 --run-id stage06_ff48_<ngày>
```

Lượt chạy gồm 30 cửa sổ × 4 cấu hình dừng × 6 thuật toán = 720 cấu hình. Mỗi cấu hình đo 3 lần và lấy trung vị wall/CPU. Thời gian chạy khoảng 1 giờ, phần lớn nằm ở Case 3 với tol 1e-8.

## Resume sau gián đoạn

```bash
.venv/bin/python -B -m experiments.portfolio_stage6 --run-id stage06_ff48_<ngày> --resume
```

- Checkpoint được lưu theo từng cấu hình tại `runs/<dataset>_<W>_<stop>_<alg>/`.
  - `arrays.npz` chứa x_raw, x_portfolio và lợi suất ngoài mẫu.
  - `row.json` được ghi **sau cùng**. Cấu hình chỉ được coi là hoàn tất khi đã có `row.json`; nếu chưa có thì cấu hình sẽ được chạy lại từ đầu.
- Nghiệm tham chiếu và các kiểm tra mô hình được lưu theo cửa sổ tại `windows/<dataset>_<W>/`, gồm `reference.json`, `reference.npz` và `history.csv`.
- Trước khi resume, runner so sánh hash SHA-256 của config, dữ liệu và mã nguồn (danh sách `CODE_FILES` trong runner) với `manifest.json`.
  - Nếu khác nhau, runner dừng để tránh trộn kết quả. Khi đó hãy dùng run-id mới.
- Chạy mới với một run-id đã tồn tại sẽ bị từ chối; runner không bao giờ ghi đè.
- Sau khi chạy xong hoặc resume xong, runner tự gom checkpoint thành `runs.csv`, `failures.csv`, `reference_checks.csv`, `oos_returns.csv`, `weights.csv.gz` và `history_representative.csv.gz`.
- `complete.json` ghi số cấu hình đã có so với số dự kiến.

## Phân tích

`experiments.analyze_stage6` chỉ đọc CSV và NPZ của run, không chạy solver. Script kiểm tra đủ 720 cấu hình (mỗi cặp stop × thuật toán có đúng 30 cửa sổ) và đủ 30 nghiệm tham chiếu, rồi tạo:

- **Bảng** `tables/` (CSV, độ chính xác đầy đủ):
  - 1: tham số
  - 2–5: hiệu năng theo từng cấu hình dừng
  - 6: ghép cặp IRFBSM relaxed mu với IRFBSM gốc
  - 7: tài chính
  - 8: active, HHI, turnover
  - 9: so sánh hai mức tol
  - 10: độ nhạy KKT theo ngưỡng support, kiểm tra nghiệm tham chiếu
- **Hình** `figures/fig01..fig13` (PNG và PDF).

## Quy ước

- Lượt official (đạt chuẩn) khi: status = stopped, r_VIP < tol và r_feas < tol, đánh giá trên x_raw.
- Lợi suất ngoài mẫu: `R_test @ x_portfolio`, với x_portfolio = P_C(x_raw). Danh mục được tái cân bằng hàng tháng về tỷ trọng mục tiêu; chưa trừ chi phí giao dịch.
- Mức giảm khi ghép cặp: `100·(orig − relaxed)/orig`. Chỉ tính các cặp mà cả hai lượt đều official. Thắng/hòa/thua về số vòng so sánh chính xác; về thời gian, hòa khi chênh lệch trong ±5%.
- Cửa sổ đại diện được chọn trước khi chạy: W1, W15, W30. Lịch sử của chúng ghi theo case3_1e-8 và không tính vào thời gian benchmark.

## Giai đoạn 7 — FF100 (cùng runner/analyzer)

```bash
.venv/bin/python -B -m experiments.portfolio_stage6 --config configs/stage_07.json --run-id stage07_ff100_<ngày> [--resume]
.venv/bin/python -B -m experiments.analyze_stage6 --run-id stage07_ff100_<ngày>
```

`configs/stage_07.json` giống `stage_06.json` ở mọi mục, chỉ khác `datasets=["FF100"]`, `stage` và `scope` (có test kiểm tra).

Analyzer tạo thêm hai bảng (có cho cả FF48 và FF100):

- **table11:** số ô điền 0 theo cửa sổ train/test và tài sản bị ảnh hưởng. Kèm kiểm tra tính duy nhất trên mặt support của nghiệm tham chiếu (nullity của [R_S; 1ᵀ; μ_Sᵀ] và bù chặt), không suy luận chỉ từ rank(R).
- **table12:** sai khác lợi suất trong mẫu (RMSE của R_train·(x − x*)) và ngoài mẫu so với nghiệm tham chiếu.

Có thể dùng `--root <thư mục>` để chạy analyzer trên một bản sao mà không ghi vào `results/`.
