# Báo cáo Giai đoạn 5 — Rolling window và pilot W1–W3 (FF48, FF100)

Ngày 2026-12-11 (Asia/Saigon). Run: `results/stage05_20261211/`. Cấu hình: `configs/stage_05.json`.
Trạng thái: **REVIEW**. Đã hoàn tất và kiểm thử; chưa được người dùng phê duyệt.

## 1. Mục tiêu và phạm vi

Người dùng phê duyệt Giai đoạn 4 và cho phép thực hiện duy nhất Giai đoạn 5 qua văn bản “PHÊ DUYỆT GIAI ĐOẠN 4 — TRIỂN KHAI GIAI ĐOẠN 5”.

Đã làm:
- Xây lịch đủ 30 cửa sổ và kiểm thử việc cắt dữ liệu.
- Chạy pilot **W1–W3** cho FF48 và FF100: 6 thuật toán × 4 cấu hình dừng (Case 1, Case 2, Case 3 với tol 1e-5; Case 3 với tol 1e-8).
- Tạo x_portfolio, tính lợi suất ngoài mẫu và chỉ tiêu tài chính, đối chứng với benchmark 1/N và nghiệm tham chiếu độc lập.

Không làm: chạy W4–W30, FF10, SA-IFB, Giai đoạn 6. Không sửa solver, stopping, mô hình, phép chiếu, test cũ hay output đã duyệt.

## 2. File tạo/sửa

| File | Nội dung |
|---|---|
| `experiments/rolling_window.py` (mới) | `make_windows` (30 cửa sổ theo tháng lịch), `slice_window` (kiểm tra đủ tháng, train trước test, đếm ô đã điền 0 trong train/test) |
| `portfolio_metrics.py` (mới) | Lợi suất ngoài mẫu, annualization, m/σ, wealth, Herfindahl, active, hai loại turnover |
| `experiments/portfolio_stage5.py` (mới) | Runner: nghiệm tham chiếu mỗi cửa sổ, `run_one` (x_raw → x_portfolio, chẩn đoán trước/sau), tổng hợp, ghép cặp, hình |
| `configs/stage_05.json` (mới) | Cấu hình khóa trước khi chạy |
| `tests/test_rolling_portfolio.py` (mới) | 13 test |
| `AGENTS.md`, `docs/PROGRESS.md` (sửa) | Ghi phê duyệt GĐ4 và quyết định GĐ5 |

Đã kiểm tra lại AGENTS/PROGRESS: các quyết định GĐ4 ghi lại sau lần commit f28c79e ghi đè vẫn còn nguyên. Không revert commit nào của người dùng. Không commit/push.

## 3. Giao thức

- **Mô hình, splitting, phép chiếu, tham chiếu, tham số 6 thuật toán:** giữ nguyên như GĐ4.
  - FBM 1.99/L; Tseng 0.99/L; Tseng LS σ=5/L.
  - RFBSM, IRFBSM, relaxed mu: γ0=1/L, mu=.5, theta=.8, alpha=.1 (RFBSM không có alpha); relaxed mu thêm c=.5, p=1.1.
  - lambda_reg=0.001 cố định.
- **Dừng:** Case 1 (‖x_{k+1}−x_k‖), Case 2 (r_feas), Case 3 (r_VIP + r_feas, γ_ref=1/L). So sánh chặt (<), check_initial=True, max_iter=100000. Wall/CPU là trung vị của 3 lần đo, BLAS 1 luồng.
- **Lượt chính thức (official):** status=stopped, optimality_met (r_VIP < tol) và feasible_met (r_feas < tol), đánh giá trên **x_raw**. Lượt không chính thức được lưu ở `failures.csv` và nhóm `non_official`.
- **x_portfolio = P_C(x_raw)** trên C của cửa sổ train, áp dụng cho cả 6 thuật toán. Lưu norm hiệu chỉnh, thời gian chiếu (≤ 0.5 ms), r_feas/r_VIP/objective gap trước và sau. Objective gap âm của x_raw được giữ nguyên, không ép về 0.
- **Lợi suất ngoài mẫu:** `R_test @ x_portfolio`, tức tái cân bằng hàng tháng về cùng tỷ trọng mục tiêu, không phải buy-and-hold 12 tháng.
- **Chỉ tiêu:**
  - annual_return = 12·mean; annual_volatility = √12·std (ddof=1); Sharpe = m/σ theo Sơn, không trừ lãi suất phi rủi ro.
  - Active: |x| > 1e-5. Herfindahl = Σx².
  - Wealth = ∏(1+r).
  - Hai loại turnover tính theo L1 đầy đủ (không chia 2), **không tương đương nhau**:
    - target_turnover: ‖x_w − x_{w−1}‖₁, chỉ thay đổi trọng số mục tiêu.
    - trading_turnover: tổng ‖x_target − x_drift‖₁ hàng tháng, gồm cả giao dịch tái cân bằng do giá trôi.
  - Tháng đầu (mua từ tiền mặt) không tính. Chưa có chi phí giao dịch.

## 4. Rolling window và dữ liệu

- Đủ 30 cửa sổ: W1 train 1971-07..1976-06 / test 1976-07..1977-06, W30 train 2000-07..2005-06 / test 2005-07..2006-06. Ghép các tháng OOS cho đúng 360 tháng liên tục 1976-07..2006-06, không trùng (`windows.csv`).
- Không rò rỉ dữ liệu: test đã thử cộng +0.5 vào toàn bộ dữ liệu test, kết quả R_train, rho, L và phép chiếu không đổi.
- Số ô FF100 đã điền 0 theo cửa sổ: W1 36 (train) + 0 (test); W2 36+12; W3 48+0. Tổng 136 ô trong 1971-07..2006-06 khớp manifest. FF48 không có ô thiếu.
- Nghiệm tham chiếu mỗi cửa sổ có sai số KKT ≤ 1.3e-12; CLARABEL và SLSQP khớp tới ≤ 7e-9. FF100 có rank(R)=60 < 100 nên không mặc định nghiệm là duy nhất.

## 5. Kết quả hiệu năng (`runs.csv`, `paired_relaxed_vs_irfbsm.csv`)

**Số lượt official:**

| Bộ | Case 1 | Case 2 | Case 3 tol 1e-5 | Case 3 tol 1e-8 |
|---|---|---|---|---|
| FF48 | 3/18 (chỉ FBM) | 0/18 | **18/18** | **18/18** |
| FF100 | 3/18 (chỉ FBM) | 0/18 | **18/18** | **18/18** |

- **Case 2:** cả 36 lượt dừng ở **0 vòng**, vì x0 = 1/N đã khả thi. r_VIP tại đó là 0.014–0.029, chưa tối ưu, nên không phải lượt official. Không đổi x0.
- **Case 1:** 30/36 lượt dừng sớm khi r_VIP còn 1.5e-5 đến 1.2e-4. Tseng/Tseng LS còn vi phạm khả thi tới 1e-4. Chỉ FBM đạt yêu cầu.
- **Tái lập:** cả 144 lượt cho x giống hệt nhau qua 3 lần lặp.

**IRFBSM relaxed mu so với IRFBSM gốc (Case 3, đều official):**

| Bộ | Cửa sổ | Vòng, tol 1e-5 | Vòng, tol 1e-8 |
|---|---|---|---|
| FF48 | W1 / W2 / W3 | −8.6% / −8.1% / −9.5% | −8.6% / −8.1% / −9.6% |
| FF100 | W1 / W2 / W3 | −8.1% / −6.5% / −5.8% | −8.3% / −6.7% / −5.9% |

- Relaxed mu thắng 12/12 cặp về số vòng. Wall time giảm 1.7–12.5% (biến động hơn số vòng).
- Ở Case 1, relaxed mu cũng ít vòng hơn (−0.9% đến −7.8%), nhưng các lượt này không official.

**Số vòng trung bình qua 3 cửa sổ (Case 3):**

| Bộ | tol | FBM | Tseng | Tseng LS | RFBSM | IRFBSM | Relaxed mu |
|---|---|---:|---:|---:|---:|---:|---:|
| FF48 | 1e-5 | 641 | 1670 | 1490 | 2750 | 2480 | 2260 |
| FF48 | 1e-8 | 1580 | 3590 | 2970 | 6760 | 6090 | 5550 |
| FF100 | 1e-5 | 1490 | 4550 | 4620 | 6060 | 5610 | 5250 |
| FF100 | 1e-8 | 6330 | 14400 | 11800 | 25700 | 23800 | 22200 |

FBM (γ = 1.99/L) vẫn nhanh nhất, ít vòng hơn relaxed mu khoảng 3.5 lần. Họ thuật toán thích nghi tự hạ γ xuống khoảng 0.6–0.8/L.

## 6. Tác động của tol 1e-5 so với 1e-8

- **Ở tol 1e-8:** cả 6 thuật toán cho danh mục gần như trùng nhau và trùng nghiệm tham chiếu. Sai khác Sharpe giữa các thuật toán ≤ 1e-5. Khoảng cách tới nghiệm tham chiếu ≤ 3.7e-6 (FF48) và ≤ 1.7e-5 (FF100).
- **Ở tol 1e-5:**
  - Trọng số lệch nghiệm tham chiếu tới 3.6e-3 (FF48) và 1.7e-2 (FF100), dù objective gap chỉ ≤ 7e-8.
  - Hệ quả là Sharpe lệch rất nhỏ: FF48 1.3151–1.3155 so với 1.3151 của nghiệm tham chiếu; FF100 0.5216–0.5237 so với 0.5214.
  - Tseng và Tseng LS ở gần nghiệm tham chiếu hơn, vì phép chiếu cuối loại bỏ phần vi phạm khả thi của chúng.
- **Phép chiếu cuối:**
  - Norm hiệu chỉnh ≤ 1.2e-6 (Tseng, Tseng LS) và ≤ 1e-7 (họ RFBSM). FBM không cần hiệu chỉnh vì iterate của nó vốn đã khả thi.
  - Sau khi chiếu, r_feas ≤ 3e-14 và r_VIP vẫn < tol.
- **Lưu ý về chứng nhận KKT:** ở tol 1e-5, stationarity của x_portfolio lên tới 0.30. Nguyên nhân là các tỷ trọng cỡ 1e-6 bị tính vào support (ngưỡng 1e-9). Ở tol 1e-8, chỉ số này ≤ 1e-6. Đây là dấu hiệu tol 1e-5 lỏng, không phải lỗi của phép chiếu.

## 7. Kết quả tài chính W1–W3 (36 tháng OOS 1976-07..1979-06, Case 3 tol 1e-5, official)

| Bộ | Danh mục | Lợi suất năm | Độ biến động năm | m/σ | Wealth | Active | HHI | Turnover giao dịch | Turnover mục tiêu |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FF48 | 6 thuật toán | 0.1141–0.1142 | 0.0868 | 1.3151–1.3155 | 1.391 | 5.67 | 0.386–0.388 | 1.94 | 1.38 |
| FF48 | 1/N | 0.1171 | 0.1539 | 0.761 | 1.370 | 48 | 0.021 | 0.80 | 0 |
| FF100 | 6 thuật toán | 0.0755–0.0756 | 0.1444–0.1448 | 0.5216–0.5237 | 1.215–1.216 | 7 | 0.195–0.198 | 2.31–2.33 | 1.69–1.71 |
| FF100 | 1/N | 0.1889 | 0.1652 | 1.143 | 1.685 | 100 | 0.010 | 0.65 | 0 |

- **Chất lượng danh mục giữa các thuật toán là tương đương:** khác biệt tài chính nhỏ hơn nhiều so với khác biệt giữa mô hình và 1/N.
- Mô hình ở FF48 có m/σ cao hơn 1/N, nhưng ở FF100 thì thấp hơn 1/N. Mới có 36 tháng nên **không** được kết luận về hiệu quả mô hình.
- Mô hình tập trung vào 6–7 tài sản. Turnover giao dịch lớn hơn turnover mục tiêu do có tái cân bằng hàng tháng.
- Hình: `figures/iterations_case3_1e-5`, `iterations_case3_1e-8` và `wealth_case3_1e-5`, mỗi hình có cả bản .png và .pdf.

## 8. Kiểm thử và tái lập

```bash
.venv/bin/python -B -m unittest discover -s tests -v          # 149 pass, 0 fail, 0 skip
.venv/bin/python -B -m experiments.portfolio_stage5 --run-id <run-id mới>   # khoảng 15 phút
```

**149 pass** (136 test cũ giữ nguyên + 13 test mới). Log ở `docs/reviews/stage_05_tests.txt`. Các test mới phủ:
- cửa sổ đầu/cuối, đủ 30 cửa sổ, OOS liên tục và không trùng;
- không rò rỉ dữ liệu test;
- số ô điền 0 theo cửa sổ (tổng 136);
- công thức R_test @ x, annualization và m/σ (kể cả trường hợp σ=0), hai loại turnover, benchmark 1/N;
- phép chiếu cuối (khả thi, giữ trạng thái của x_raw);
- Case 2 dừng 0 vòng không được coi là official; max_iter không official;
- tính tái lập.

Runner từ chối ghi đè run-id đã tồn tại.

## 9. Giới hạn và quyết định cần duyệt

- Mới có 3/30 cửa sổ: các phần trăm cải thiện và chỉ tiêu tài chính chưa đại diện cho toàn kỳ.
- Case 1 và Case 2 (tol 1e-5) hầu như không cho nghiệm tối ưu. Case 2 luôn dừng ở 0 vòng vì x0 khả thi. Đề xuất GĐ6 vẫn chạy chúng để tái lập theo Sơn, nhưng chỉ dùng làm phân tích phụ.
- Tol 1e-5 làm trọng số lệch tới 1e-2 ở FF100, nhưng ảnh hưởng tới Sharpe chỉ khoảng 1e-3. Đề xuất GĐ6/7 giữ Case 3 tol 1e-5 làm tiêu chuẩn chính và tol 1e-8 làm kiểm tra độ nhạy, như đã duyệt.
- FBM với bước 1.99/L luôn nhanh nhất. Báo cáo cuối cần trình bày trung thực điểm này.
- Thời gian dự kiến cho GĐ6–7 đủ 30 cửa sổ: khoảng 2.5 giờ, chủ yếu ở FF100 Case 3 tol 1e-8.

**Tiêu chí nghiệm thu GĐ5 — đạt:**
- runner rolling đúng lịch, không rò rỉ;
- pilot đối chiếu được với bộ giải tham chiếu;
- lưu đầy đủ status, failure, iterations, CPU/wall, call counts, trọng số raw/portfolio và lợi suất;
- đủ thông tin để duyệt cấu hình chính thức.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 5. Tôi chưa triển khai giai đoạn tiếp theo.
