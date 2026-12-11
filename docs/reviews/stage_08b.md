# Giai đoạn 8B — Benchmark tài chính (EW, GMV, IVP, S-GMV)

Trạng thái: **REVIEW**. Run: `results/stage08b_benchmarks_20261211/`, config `configs/stage_08b.json`. Phần 8A: **SKIPPED** theo quyết định người dùng.

## 1. Phạm vi
FF48 và FF100, 30 cửa sổ mỗi bộ (60 cửa sổ × 3 benchmark mới = 180 lời giải/tính toán), 360 tháng OOS 1976-07..2006-06. Không bán khống, sum x = 1, không ràng buộc lợi suất mục tiêu cho benchmark, điền 0 dữ liệu thiếu, tái cân bằng hàng tháng. Nghiệm tham chiếu và 6 thuật toán (case3_1e-5, x_portfolio) **tái sử dụng** từ GĐ6/GĐ7, không chạy lại solver; lợi suất tính lại khớp lợi suất đã lưu tuyệt đối (sai khác 0.0, 16/16 chuỗi). Toàn bộ chạy ~10 s nên không cần song song/checkpoint; `complete.json` ghi `"stage": "8B"`, không ghi đè nếu đã có.

## 2. File
Tạo: `experiments/financial_benchmarks.py`, `experiments/stage8b_benchmarks.py`, `configs/stage_08b.json`, `tests/test_stage8b.py` (7 test), báo cáo/log này. Không sửa thuật toán, `portfolio_model.py`, `portfolio_metrics.py`, `stopping_criteria.py`, test cũ hay kết quả GĐ3–7.

## 3. Công thức
- GMV: min x'Σx, sum x=1, x≥0; Σ = covariance mẫu ddof=1 từ train. Giải dạng ||Xc x||²/(T−1) bằng CLARABEL + SLSQP (không nghịch đảo Σ), chọn theo sai số KKT nhỏ nhất.
- IVP: w_i ∝ 1/std_i (ddof=1). Không có tài sản độ biến động ~0 (std nhỏ nhất 0.025) nên không cần quyết định xử lý.
- S-GMV: Ledoit–Wolf (2004, J. Multivariate Anal. 88:365–411), F = mI, S = Xc'Xc/T (chuẩn hóa 1/T như bài báo), m = tr(S)/N, d² = ||S−mI||²_F/N, b̄² = Σ_t||x_t x_t'−S||²_F/(N T²), δ = min(b̄², d²)/d². Không có scikit-learn nên tự cài đặt bằng numpy; test đối chiếu với định nghĩa dạng vòng lặp. **Bài báo Ledoit–Wolf không có trong `reference/`** (nguồn còn thiếu).
- Chỉ tiêu: `portfolio_metrics.py` đã duyệt; m/σ **không trừ lãi suất phi rủi ro**.

## 4. Kiểm tra
- 168 test OK (161 cũ + 7 mới), log `docs/reviews/stage_08b_tests.txt`.
- GMV: KKT ≤ 7.4e-10, hai solver lệch ≤ 1.3e-8, objective spread ≤ 6.7e-15; Σ FF100 rank 59 (<100), λ_min ≈ −6e-17 (PSD trong sai số máy). S-GMV: δ 0.041–0.213, λ_min ≥ 9.5e-5, KKT ≤ 4.8e-9.
- Ghi chú: trên dữ liệu ngẫu nhiên T<N có thể tồn tại danh mục phương sai 0 ⇒ GMV không duy nhất và KKT tương đối không xác định; không xảy ra trên FF48/FF100 (objective nhỏ nhất 3.7e-4).

## 5. Kết quả (360 tháng, không phí) — `tables/table2_research_vs_benchmarks.csv`
| Dataset | Chiến lược | Lợi suất năm | Vol năm | m/σ | Wealth | Active TB | Trading TO/năm |
|---|---|---|---|---|---|---|---|
| FF48 | EW | 0.1405 | 0.1559 | 0.902 | 45.8 | 48 | 0.37 |
| FF48 | GMV | 0.1255 | 0.1158 | 1.083 | 34.7 | 7.9 | 0.72 |
| FF48 | IVP | 0.1402 | 0.1517 | 0.925 | 46.3 | 48 | 0.39 |
| FF48 | S-GMV | 0.1277 | 0.1160 | **1.101** | 37.0 | 11.1 | 0.74 |
| FF48 | Mô hình NC | 0.1213 | 0.1187 | 1.022 | 30.3 | 8.3 | 0.93 |
| FF100 | EW | 0.1620 | 0.1655 | 0.979 | 82.3 | 100 | 0.27 |
| FF100 | GMV | 0.1578 | 0.1427 | **1.106** | 81.2 | 7.9 | 1.09 |
| FF100 | IVP | 0.1630 | 0.1612 | 1.011 | **86.6** | 100 | 0.30 |
| FF100 | S-GMV | 0.1551 | 0.1405 | 1.104 | 75.5 | 11.0 | 0.97 |
| FF100 | Mô hình NC | 0.1548 | 0.1464 | 1.058 | 73.1 | 7.8 | 1.25 |

6 thuật toán trùng mô hình NC (m/σ 1.0216–1.0218 FF48; 1.0579–1.0582 FF100) — đó là cùng một chiến lược, không phải 6 chiến lược độc lập.

**Nhận xét (chưa kiểm định thống kê):** mô hình nghiên cứu có m/σ cao hơn EW và IVP nhưng **thấp hơn GMV và S-GMV** ở cả hai bộ dữ liệu; có wealth thấp nhất và trading turnover cao nhất trong 5 chiến lược. EW/IVP có wealth cao nhất nhưng biến động lớn nhất.

## 6. Bảng/hình
Bảng: table1 (11 chiến lược × 2 bộ), table2 (rút gọn), table3 (kiểm tra solver/δ/IVP từng cửa sổ), table4 (tái sử dụng). Hình mỗi bộ (PNG+PDF): fig01 wealth, fig02–04 lợi suất/vol/m/σ, fig05 risk–return, fig06 active, fig07 HHI, fig08 turnover, fig09 heatmap trọng số.

## 7. Tái lập
```bash
.venv/bin/python -B experiments/stage8b_benchmarks.py --config configs/stage_08b.json   # từ chối nếu run đã complete
.venv/bin/python -B -m unittest discover -s tests -v
```

## 8. Hạn chế
Chưa có kiểm định ý nghĩa (8C), chưa tính phí (8E). Mô hình NC có ràng buộc lợi suất ρ = lợi suất trong mẫu của 1/N, benchmark thì không — đây là khác biệt mô hình, không phải lỗi. Thiếu bài báo Ledoit–Wolf trong project.

ĐANG CHỜ DUYỆT PHẦN 8B. TÔI CHƯA TRIỂN KHAI PHẦN 8C.
