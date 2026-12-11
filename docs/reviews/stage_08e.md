# Giai đoạn 8E — Độ nhạy dữ liệu thiếu (FF100) và chi phí giao dịch

Trạng thái: **REVIEW**. Run `results/stage08e_missing_costs_20261211/`, config `configs/stage_08e.json`.

## 1. Chi phí giao dịch (hạch toán tự tài trợ)
Tháng t trong 360 tháng OOS, x_t = tỷ trọng mục tiêu:
- Tỷ trọng trước tái cân bằng: w_pre,t = x_{t−1}⊙(1+r_{t−1})/(1+x_{t−1}·r_{t−1}).
- Khối lượng giao dịch: τ_t = ||x_t − w_pre,t||₁ (mua + bán, L1 đầy đủ) — chính là trading turnover đã duyệt; tháng đầu τ=0 (không tính mua ban đầu).
- Chi phí: c·τ_t (tỷ lệ trên tài sản trước giao dịch), c ∈ {0, 10, 25, 50} bps, 1 bps = 1e-4.
- Lợi suất ròng: r_net,t = (1 − c·τ_t)(1 + x_t·r_t) − 1; wealth ròng = Π(1 + r_net,t) (không trừ tổng phí năm vào wealth cuối).
- Xấp xỉ: τ tính trên tài sản trước phí, bỏ qua việc phí làm giảm quy mô giao dịch (sai số bậc (c·τ)², ≤ (0.005·2)² ≈ 1e-4 tương đối mỗi tháng). Phí là **giả định**, không phải chi phí thực đã xác minh.
- Kiểm tra: 0 bps khớp 8B tuyệt đối (wealth, turnover).

m/σ sau phí (fill-zero):

| Dataset | Chiến lược | 0 | 10 | 25 | 50 bps | Wealth 0→50 bps |
|---|---|---|---|---|---|---|
| FF48 | Mô hình NC | 1.022 | 1.013 | 1.001 | 0.980 | 30.3 → 26.3 (−13.0%) |
| FF48 | EW | 0.902 | 0.899 | 0.896 | 0.890 | 45.8 → 43.3 |
| FF48 | GMV | 1.083 | 1.077 | 1.067 | 1.050 | 34.7 → 31.1 |
| FF48 | IVP | 0.925 | 0.922 | 0.918 | 0.912 | 46.3 → 43.7 |
| FF48 | S-GMV | 1.101 | 1.094 | 1.083 | 1.066 | 37.0 → 33.1 |
| FF100 | Mô hình NC | 1.058 | 1.049 | 1.036 | 1.013 | 73.1 → 60.6 (−17.1%) |
| FF100 | EW | 0.979 | 0.977 | 0.975 | 0.970 | 82.3 → 79.0 |
| FF100 | GMV | 1.106 | 1.098 | 1.086 | 1.065 | 81.2 → 68.9 |
| FF100 | IVP | 1.011 | 1.009 | 1.006 | 1.002 | 86.6 → 82.8 |
| FF100 | S-GMV | 1.104 | 1.096 | 1.085 | 1.067 | 75.5 → 65.2 |

Mô hình NC có turnover cao nhất (FF48 0.93/năm, FF100 1.25/năm) nên chịu suy giảm lớn nhất. Thứ hạng m/σ **không đổi** ở mọi mức phí (GMV/S-GMV > NC > IVP > EW), nhưng khoảng cách NC so với IVP thu hẹp (FF100 50 bps: 1.013 vs 1.002). Chưa kiểm định ý nghĩa sau phí; trước phí đã không có chênh lệch ý nghĩa (8C).

## 2. Độ nhạy dữ liệu thiếu FF100
- Phương án so sánh: loại tài sản có **bất kỳ ô thiếu nào trong 60 tháng train** (chỉ dùng thông tin train). Tháng test thiếu thuộc universe giữ vẫn ghi 0 như chính sách chính (vì lúc quyết định không biết trước) — chỉ xảy ra ở W24, W25 (24 ô mỗi cửa sổ); đây là lựa chọn mặc định có thể triển khai thời gian thực, **người dùng nên xác nhận**.
- Universe: 96–100 tài sản (W8–W24 đủ 100). Mô hình NC giải lại bằng bộ giải tham chiếu độc lập (KKT ≤ 9e-11), ρ tính lại trên universe rút gọn; 4 benchmark tính lại tương tự. Không chạy lại 6 thuật toán.
- Trọng số NC lệch L1 tới 1.37 (W29), 1.21 (W30), 0.95 (W1) — tức là danh mục thay đổi mạnh ở các cửa sổ có tài sản thiếu.

| FF100, 0 bps | m/σ fill-zero | m/σ loại thiếu | Wealth fill-zero | Wealth loại thiếu |
|---|---|---|---|---|
| Mô hình NC | 1.058 | 1.068 | 73.1 | 77.2 |
| EW | 0.979 | 0.982 | 82.3 | 84.8 |
| GMV | 1.106 | 1.087 | 81.2 | 72.7 |
| IVP | 1.011 | 1.013 | 86.6 | 89.0 |
| S-GMV | 1.104 | 1.087 | 75.5 | 70.8 |

Hai chính sách là hai bài toán/universe khác nhau; không so objective. Kết luận định tính không đổi (GMV/S-GMV vẫn ≥ NC > IVP > EW), nhưng khoảng cách NC–GMV thu hẹp từ 0.048 còn 0.019 ⇒ kết quả FF100 nhạy với chính sách dữ liệu thiếu.

## 3. Bảng/hình, tái lập
`tables/table1_costs.csv`, `table2_ff100_drop_universe.csv`, `net_returns.csv.gz`; hình fig01 m/σ theo phí, fig02 wealth theo phí, fig03 đường wealth ròng, fig04 chiến lược sau phí, fig05 fill-zero vs loại thiếu (PNG+PDF).
`.venv/bin/python -B experiments/stage8_runner.py --part e --config configs/stage_08e.json`

## Đính chính 9A (2026-12-11, xem `docs/reviews/stage_09a.md`)
- Lời gọi toán tử: IRFBSM/relaxed dùng 2 B + 1 prox chính mỗi vòng; tính cả kiểm tra dừng Case 3 là ≈3 B + 2 prox (không phải “2 B, ~1.33 prox”). Cột n_B trong bảng 8C là n_B_total.
- Thứ hạng m/σ chính xác **có thay đổi**: FF100 fill-zero GMV > S-GMV ở 0–25 bps nhưng S-GMV > GMV ở 50 bps; FF100 loại thiếu S-GMV ≥ GMV. Bất biến: mô hình NC luôn hạng 3, trước IVP và EW.
- Công thức phí là quy ước xấp xỉ; bỏ phát biểu cận sai số (c·τ)² chưa được chứng minh.
- Timing FF48 (GĐ6, tuần tự): giảm wall TB/trung vị 6.19%/5.54% tại 1e-5, 16/14/0 (±5%).
