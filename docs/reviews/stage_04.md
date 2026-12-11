# Báo cáo Giai đoạn 4 — Dữ liệu tài chính, mô hình và nghiệm tham chiếu

Ngày 2026-12-11 (Asia/Saigon). Run chính: `results/stage04_20261211_ff48_ff100/`. Run `results/stage04_20261211/` (có FF10) đã **bị thay thế**, chỉ giữ lại để đối chiếu. Máy: Linux, `.venv` (Python 3.12).
Trạng thái: **REVIEW**. Đã hoàn tất và kiểm thử; chưa được người dùng phê duyệt.

## 1. Mục tiêu và phạm vi đã thực hiện

Người dùng đã chốt ba quyết định ngày 2026-12-11: (1) không bán khống, mô hình (1.9) của Sơn; (2) FF100 điền 0 cho ô thiếu; (3) so sánh công bằng và kiểm chứng bằng bộ giải độc lập. Sau đó người dùng yêu cầu "làm giai đoạn 4".

Đã làm: đọc và làm sạch dữ liệu kèm manifest; cài đặt mô hình, B, L và phép chiếu chính xác lên C; kiểm tra gradient, L và phép chiếu; tính nghiệm tham chiếu độc lập cho cửa sổ W1 của FF48 và FF100; chạy smoke 6 thuật toán trên **một** cửa sổ (W1) cho mỗi bộ FF48 và FF100. Người dùng đã yêu cầu bỏ FF10 (2026-12-11), nên FF10 không thuộc phạm vi từ đây.

Không làm: rolling window, backtest, đánh giá ngoài mẫu, SA-IFB, chạy lại GĐ3. Không sửa solver, `stopping_criteria.py`, `common_libs.py`, test cũ hay output GĐ3.

## 2. File đã tạo/sửa

| File | Nội dung |
|---|---|
| `portfolio_model.py` (mới) | `PortfolioProblem` (B, f, objective, L, prox), `project_simplex`, `project_simplex_affine` |
| `experiments/portfolio_data.py` (mới) | Đọc xlsx, kiểm tra tháng, cột, đơn vị; điền 0 cho mã thiếu; manifest, SHA-256; cắt cửa sổ |
| `experiments/reference_solver.py` (mới) | CLARABEL (CVXPY) + SciPy SLSQP; chứng nhận KKT độc lập |
| `experiments/portfolio_stage4.py` (mới) | Runner GĐ4: manifest, kiểm tra mô hình, nghiệm tham chiếu, smoke |
| `configs/stage_04.json` (mới) | Cấu hình khóa trước khi chạy |
| `tests/test_portfolio_model.py` (mới) | 10 test: phép chiếu, mô hình, tham chiếu, dữ liệu |
| `AGENTS.md`, `docs/PROGRESS.md` (sửa) | Ghi lại quyết định GĐ4 (đã bị commit f28c79e ghi đè) và trạng thái |
| `docs/reviews/stage_04.md`, `stage_04_tests.txt` (mới) | Báo cáo và log test |

Môi trường: `.venv` (gitignored) do người dùng yêu cầu tạo; đã cài numpy, pandas, scipy 1.18.1, cvxpy 1.9.4 (CLARABEL), openpyxl, matplotlib. Không commit/push.

## 3. Mô hình, splitting và tham số

```text
min_x f(x) + lambda_reg*||x||_1 + indicator_C(x)
f(x) = ||R x - rho 1_T||^2 / T,  C = {sum(x)=1, mean_returns@x=rho, x>=0}
mean_returns = mean(R_train, axis=0),  rho = mean(mean_returns)   # chỉ dùng train
B(x) = (2/T) R^T (R x - rho 1_T),  L = (2/T)||R||_2^2,  gamma_ref = 1/L
A = ∂(lambda_reg||.||_1 + indicator_C),  J_(gamma A) = projection_C
```

- Trên C, ||x||_1 = 1, nên `lambda_reg = 0.001` chỉ cộng hằng số. Kiểm tra bằng test: prox giống hệt nhau với lambda thuộc {0, 1e-3, 5} và gamma thuộc {1e-4, 1, 1e3}. Không dò lưới lambda.
- **Phép chiếu lên C:** đổi hai đẳng thức về dạng sum(x)=1 và d@x=0, với d=(mean_returns-rho)/||.||. Với nhân tử nu2 cố định, x(nu2) là phép chiếu của z - nu2·d lên simplex (thuật toán sắp xếp). h(nu2)=d@x(nu2) liên tục và không tăng; tìm nghiệm h=0 bằng Brent. KKT thỏa theo cấu trúc; sai số đẳng thức ≤ 1e-12·max(1, ‖z‖∞).
  - Lần thử đầu bằng semismooth Newton thất bại khi support suy biến, nên đã thay; không giữ lại mã đó.
- **Cỡ bước** (quyết định 3):

| Thuật toán | Cỡ bước |
|---|---|
| FBM | γ = 1.99/L (cố định, γ < 2/L vì B là 1/L-cocoercive) |
| Tseng | γ = 0.99/L (cố định, γ < 1/L) |
| Tseng LS | σ = 5/L, mu = .9, beta = .5, max_backtracks = 60 (như GĐ3) |
| RFBSM | γ0 = 1/L, theta = .8, mu = .5 |
| IRFBSM | γ0 = 1/L, mu = .5, theta = .8, alpha = .1 |
| IRFBSM relaxed mu | Như IRFBSM, thêm c = .5, p = 1.1 |

- Khởi tạo x0 = x_{-1} = 1/N. Dừng theo Case 3: r_VIP = ‖x - P_C(x - B(x)/L)‖ + r_feas, so sánh chặt (<), check_initial = True, max_iter = 100000. Chạy hai mức tol: 1e-5 (theo Sơn) và 1e-8 (kiểm tra độ chính xác). Wall/CPU là trung vị của 3 lần đo, BLAS 1 luồng.

## 4. Dữ liệu (data_manifest.json)

- FF48 và FF100 đều có dữ liệu 1926-07 đến 2026-09 (1203 tháng), không trùng hay thiếu tháng. Đơn vị gốc là %, chia 100 đúng một lần. SHA-256 lưu trong manifest.
- Số ô thiếu đã điền 0 trên toàn chuỗi: FF48 2400, FF100 1455. Trong giai đoạn nghiên cứu 1971-07 đến 2006-06: FF48 0, **FF100 136** (ME7 BM10: 12, ME10 BM8: 24, ME10 BM9: 24, BIG HiBM: 76). Riêng cửa sổ W1 của FF100 có 36 ô.
- FF100 có 2 ô −100% (1927-11 và 1932-03): đây là lợi suất hợp lệ (mất toàn bộ vốn), nằm ngoài giai đoạn nghiên cứu. Bộ kiểm tra chỉ từ chối giá trị < −100%.

## 5. Kiểm tra mô hình và nghiệm tham chiếu (model_checks.csv, W1 1971-07..1976-06)

| | FF48 | FF100 |
|---|---|---|
| T × n, rank(R) | 60×48, 48 | 60×100, **60** |
| L | 0.384 | 0.908 |
| Gradient (sai phân hữu hạn), sai số tương đối | 2.6e-11 | 5.8e-12 |
| L so với eigvalsh | khớp | khớp |
| Phép chiếu: khả thi / không giãn / đặc trưng / lũy đẳng | ≤1e-15 / đạt / đạt / 0 | ≤1e-15 / đạt / đạt / 0 |
| CLARABEL: stationarity KKT | 1.3e-12 | 5.7e-13 |
| SLSQP: stationarity KKT | 2.2e-10 | 2.8e-10 |
| ‖x_CLARABEL − x_SLSQP‖∞ | 6.5e-10 | 7.1e-10 |
| Support của nghiệm | 6 | 7 |
| Nghiệm duy nhất | có | **chưa chắc** (rank 60 < 100) |

- Nghiệm tham chiếu được chọn theo sai số KKT lớn nhất nhỏ nhất, không theo objective. Kết quả chọn CLARABEL ở cả hai bộ.
- SLSQP báo "Positive directional derivative" (giới hạn độ chính xác), nhưng KKT độc lập vẫn đạt.
- FF100 có 36 ô đã điền 0 trong W1. Hai bộ giải khớp nhau, nhưng nghiệm có thể không duy nhất. Từ GĐ5, nên so sánh FF100 bằng objective gap và r_VIP, không dùng khoảng cách trọng số.

## 6. Smoke W1 cho FF48 và FF100 (smoke_summary.csv)

Cả 24 lượt chạy đều `stopped` (đạt Case 3), 0 lỗi tính toán. Support đều trùng nghiệm tham chiếu (FF48: 6, FF100: 7). γ cuối ghi theo bội của 1/L.

| Bộ | tol | Thuật toán | Vòng | Wall (s) | γ cuối·L | r_feas | Obj. gap | ‖x − x*‖ |
|---|---|---|---:|---:|---:|---:|---:|---:|
| FF48 | 1e-5 | FBM | 786 | 0.25 | 1.99 | 0 | 7.0e-9 | 3.6e-3 |
| | | Tseng | 1745 | 0.59 | 0.99 | 3.5e-6 | −6.6e-9 | 2.4e-3 |
| | | Tseng LS | 1767 | 1.25 | 5 (σ) | 7.8e-6 | 4.0e-8 | 5.1e-4 |
| | | RFBSM | 3365 | 1.16 | 0.58 | 5.2e-8 | 6.9e-9 | 3.6e-3 |
| | | IRFBSM | 3019 | 1.08 | 0.58 | 5.2e-8 | 6.9e-9 | 3.6e-3 |
| | | IRFBSM relaxed mu | 2760 | 0.99 | 0.64 | 6.3e-8 | 6.8e-9 | 3.6e-3 |
| | 1e-8 | FBM | 2050 | 0.67 | 1.99 | 0 | ≈0 | 3.6e-6 |
| | | Tseng | 4304 | 1.47 | 0.99 | 3.6e-9 | −9.8e-12 | 2.3e-6 |
| | | Tseng LS | 3649 | 2.53 | 5 (σ) | 8.1e-9 | 4.1e-11 | 5.3e-7 |
| | | RFBSM | 8783 | 3.10 | 0.58 | 5.2e-11 | ≈0 | 3.6e-6 |
| | | IRFBSM | 7880 | 2.85 | 0.58 | 5.2e-11 | ≈0 | 3.6e-6 |
| | | IRFBSM relaxed mu | 7203 | 2.58 | 0.64 | 6.4e-11 | ≈0 | 3.6e-6 |
| FF100 | 1e-5 | FBM | 1118 | 0.42 | 1.99 | 0 | 5.7e-8 | 1.3e-2 |
| | | Tseng | 3503 | 1.32 | 0.99 | 6.2e-6 | −7.4e-9 | 4.9e-3 |
| | | Tseng LS | 3856 | 3.12 | 5 (σ) | 8.6e-6 | 4.3e-8 | 1.4e-3 |
| | | RFBSM | 4673 | 1.85 | 0.73 | 1.5e-7 | 5.6e-8 | 1.3e-2 |
| | | IRFBSM | 4342 | 1.70 | 0.70 | 1.3e-7 | 5.6e-8 | 1.3e-2 |
| | | IRFBSM relaxed mu | 3991 | 1.55 | 0.77 | 1.8e-7 | 5.5e-8 | 1.3e-2 |
| | 1e-8 | FBM | 5588 | 2.02 | 1.99 | 0 | ≈0 | 1.3e-5 |
| | | Tseng | 12440 | 4.70 | 0.99 | 6.0e-9 | −1.5e-11 | 5.2e-6 |
| | | Tseng LS | 10525 | 8.35 | 5 (σ) | 8.3e-9 | 4.1e-11 | 1.3e-6 |
| | | RFBSM | 23236 | 9.02 | 0.73 | 1.4e-10 | ≈0 | 1.3e-5 |
| | | IRFBSM | 21605 | 8.59 | 0.70 | 1.2e-10 | ≈0 | 1.3e-5 |
| | | IRFBSM relaxed mu | 19816 | 7.94 | 0.77 | 1.7e-10 | ≈0 | 1.3e-5 |

Hình: `figures/smoke_ff48_w1_residual.{png,pdf}` và `figures/smoke_ff100_w1_residual.{png,pdf}` vẽ r_VIP theo vòng lặp và theo wall time, ở tol 1e-8. Objective gap âm (Tseng, Tseng LS) là do iterate hơi ra ngoài C (r_feas ~ tol), nên f có thể thấp hơn f*.

Nhận xét (chỉ dựa trên 1 cửa sổ mỗi bộ, không tổng quát hóa):

- Cả 6 solver hội tụ về nghiệm tham chiếu độc lập: ở tol 1e-8, objective gap ≤ 5e-11.
- **Relaxed mu so với IRFBSM gốc** (cùng tham số, chỉ khác mu_k): giảm số vòng **8.6%** (FF48, cả hai tol), **8.1%** (FF100, tol 1e-5) và **8.3%** (FF100, tol 1e-8). Wall time giảm tương ứng 8–9%. γ cuối lớn hơn (0.64/L so với 0.58/L ở FF48; 0.77/L so với 0.70/L ở FF100). Mức cải thiện lớn hơn so với VI tổng hợp ở GĐ3 (median 5.4%), nhưng mới là 1 cửa sổ.
- IRFBSM gốc nhanh hơn RFBSM khoảng 7–10% (tác dụng của quán tính).
- **FBM với γ = 1.99/L vẫn nhanh nhất** ở cả hai bộ, khoảng 3.5–4 lần ít vòng hơn IRFBSM relaxed mu. Nguyên nhân: B tuyến tính và cocoercive nên FBM được dùng bước gần 2/L, trong khi các thuật toán thích nghi tự hạ γ xuống khoảng 0.6–0.8/L. Không được kết luận thuật toán cải tiến nhanh nhất.
- **Case 3 với tol 1e-5 lỏng với trọng số:** objective gap ≤ 6e-8, nhưng trọng số lệch tới 3.6e-3 (FF48) và 1.3e-2 (FF100). Tseng/Tseng LS lệch ít hơn nhưng lại vi phạm khả thi cỡ tol. Đây là vấn đề cần quyết định trước khi so sánh danh mục ở GĐ5.

## 7. Lệnh tái lập và kiểm thử

```bash
python3 -m venv .venv && .venv/bin/pip install numpy pandas scipy cvxpy openpyxl matplotlib
.venv/bin/python -B -m unittest discover -s tests -v     # 136 pass, 0 fail, 0 skip
.venv/bin/python -B -m experiments.portfolio_stage4 --run-id <run-id mới>   # khoảng 3 phút (FF48 + FF100)
```

Kết quả: **136 pass, 0 fail, 0 error, 0 skip** (126 test cũ + 10 test mới); log ở `docs/reviews/stage_04_tests.txt`. Runner từ chối ghi đè run-id đã tồn tại. Run đầu tiên (chọn tham chiếu theo objective) đã bị xóa trước khi có output cuối, vì tiêu chí chọn được sửa; không có output nào đã được duyệt bị ghi đè.

## 8. Giới hạn, blocker và quyết định cần duyệt

- Smoke chỉ có 1 cửa sổ và 1 lần đo trung vị của 3 lượt; chưa có ý nghĩa thống kê.
- FF100 có rank 60 < 100, nghiệm có thể không duy nhất. FF10 đã bị loại theo yêu cầu.
- λ không có tác dụng trong mô hình này (đã được chấp nhận).
- Cần người dùng quyết định cho GĐ5:
  - (a) tol chính thức: giữ 1e-5 như Sơn, hay thêm 1e-8 để so sánh trọng số;
  - (b) quy ước lợi suất ngoài mẫu: trọng số cố định tái cân bằng hàng tháng (`R_test @ x`), hay buy-and-hold 12 tháng;
  - (c) có giữ γ0 = 1/L cho các thuật toán thích nghi không;
  - (d) Tseng dùng x hay y (khả thi) làm trọng số giao dịch; mặc định là lưu x thô.

**Tiêu chí nghiệm thu GĐ4:**
- Đạt: mô hình và splitting đúng quyết định đã duyệt; gradient, L, phép chiếu đã kiểm tra; có nghiệm tham chiếu độc lập; dữ liệu có manifest; smoke W1 cho FF48 và FF100 hoàn tất.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 4. Tôi chưa triển khai giai đoạn tiếp theo.
