# Giai đoạn 8D — Độ nhạy c, p của IRFBSM relaxed mu

Trạng thái: **REVIEW**. Run `results/stage08d_sensitivity_20261211/`, config `configs/stage_08d.json`.

## 1. Thiết kế
- Cố định mu=.5, theta=.8, alpha=.1, gamma_0=1/L, Case3 tol 1e-5, max_iter 100000; công thức relaxed không đổi, không clip mu_eff.
- c ∈ {0, .1, .5, 1, 2, 5} × p ∈ {1.1, 1.5, 2, 3}; c=0 chạy một lần mỗi cửa sổ (= IRFBSM gốc). Cửa sổ chọn trước theo vị trí: W1, W8, W15, W22, W30; FF48 và FF100. Tổng **210/210 lượt**, 10 worker, checkpoint `runs/<id>/row.json`.
- Kiểm tra: c=0 khớp số vòng IRFBSM GĐ6/7 10/10; c=.5,p=1.1 khớp số vòng relaxed GĐ6/7 10/10. 210/210 official (r_VIP+r_feas < 1e-5), 0 lỗi.
- Nhóm tham số (theo `parameter_group` GĐ3, cận trên mu_eff = mu + c/2^p với k=1): **A** nếu mu_eff_upper < 1 và C(theta, mu_eff_upper) > alpha(1+alpha)/(1−alpha)²; ngược lại **B exploratory**. Nhóm A chỉ là thỏa điều kiện kiểm tra, **không phải chứng minh hội tụ** của biến thể. B: (c=2, p≤2) và (c=5, mọi p).
- Timing không dùng (chạy song song); chỉ tiêu: số vòng, n_B, tỷ lệ đạt.

## 2. Kết quả — trung vị % giảm vòng so với IRFBSM gốc (5 cửa sổ), `tables/table3_c_p_summary.csv`
| c \ p | 1.1 | 1.5 | 2 | 3 |
|---|---|---|---|---|
| FF48 0.1 | 2.0 | 1.2 | 0.4 | 0.1 |
| FF48 0.5 | **4.9** | 2.3 | 0.9 | 0.3 |
| FF48 1 | 12.0 | 3.4 | 1.1 | 0.5 |
| FF48 2 | 18.5* | 9.5* | 1.2* | 0.4 |
| FF48 5 | 24.4* | 16.4* | 7.1* | −0.3* |
| FF100 0.1 | 1.8 | 1.1 | 0.4 | 0.0 |
| FF100 0.5 | **5.8** | 2.3 | 0.9 | 0.2 |
| FF100 1 | 11.7 | 5.0 | 1.0 | 0.5 |
| FF100 2 | 17.9* | 9.4* | 2.7* | 0.0 |
| FF100 5 | 22.1* | 15.6* | 7.3* | −0.2* |
(* nhóm B exploratory)

- Ảnh hưởng c: tăng c làm giảm số vòng nhiều hơn (ở p nhỏ). Ảnh hưởng p: p lớn làm mu_k tắt nhanh ⇒ hiệu ứng biến mất (p=3 ≈ 0%).
- Cấu hình làm **tăng** số vòng ở một số cửa sổ: p ∈ {2, 3} với mọi c (1–3 / 5 cửa sổ, tối đa +2.1% ở FF48 c=5,p=3); c=5,p=3 có trung vị âm ở cả hai bộ. Không cấu hình nào không đạt chuẩn.
- Mức giảm lớn nhất (c=5,p=1.1: ~22–24%) thuộc nhóm B (mu_eff vòng đầu tới 2.83) — chỉ là quan sát exploratory. Trong nhóm A, c=1,p=1.1 (mu_eff_upper .967, sát 1) giảm ~12%.
- Lịch sử gamma W15 (`gamma/`, `figures/fig04_gamma_history`): c lớn giữ γ_k lớn hơn ở các vòng đầu vì mu_eff lớn hơn trong min; γ_k không tăng.
- **Giữ c=.5, p=1.1 là cấu hình chính thức** của GĐ6–7; không chọn lại tham số tốt nhất trên dữ liệu đánh giá (các cửa sổ này là OOS-period, kết quả chỉ mô tả độ nhạy).

## 3. Bảng/hình, tái lập
table0 raw, table1 c=0 khớp, table2 theo cửa sổ, table3 tóm tắt; fig01 heatmap, fig02 theo c, fig03 theo p, fig04 gamma (PNG+PDF).
`.venv/bin/python -B experiments/stage8_runner.py --part d --config configs/stage_08d.json --workers 10` (chạy lại cùng lệnh để resume; đổi config bị từ chối).
