# Giai đoạn 8C — Kiểm định thống kê m/σ và phân tích hiệu năng thuật toán

Trạng thái: **REVIEW**. Run `results/stage08c_tests_20261211/`, config `configs/stage_08c.json`. Người dùng yêu cầu trình phương pháp rồi triển khai luôn (2026-12-11); phương pháp dưới đây là đề xuất đã chạy, có thể đổi nếu người dùng không đồng ý.

## 1. Phương pháp
- So sánh: mô hình nghiên cứu (trọng số tham chiếu, chuỗi 360 tháng 8B) với EW, GMV, IVP, S-GMV; 4 cặp × 2 dataset = 8 kiểm định.
- Thống kê: Δ = m/σ(NC) − m/σ(benchmark), m/σ = √12·mean/std(ddof=1) (Sơn; **không trừ lãi suất phi rủi ro**, không gọi là Sharpe excess).
- H0: Δ = 0; H1: Δ ≠ 0 (hai phía). α = 5%.
- Chính: **bootstrap khối tròn ghép cặp** (Politis–Romano 1992): cùng chỉ số tháng cho hai chuỗi (giữ tương quan đồng thời), khối dài b (giữ phụ thuộc thời gian). B = 10 000, seed 20261211 (+ chỉ số benchmark). p hai phía từ phân phối dịch tâm: p = (1 + #{|Δ*−Δ̂| ≥ |Δ̂|})/(B+1). CI 95% percentile của Δ*. b chính = 12 (khớp khối 12 tháng của rolling), độ nhạy b ∈ {1, 3, 6, 12, 24}.
- Phụ: Jobson–Korkie hiệu chỉnh Memmel (2003), giả thiết i.i.d. chuẩn: V = [2(1−ρ) + ½(SR_a² + SR_b² − 2SR_aSR_bρ²)]/T trên m/σ tháng, z = ΔSR/√V.
- Đa kiểm định: Holm–Bonferroni trên cả 8 kiểm định (FWER), báo thêm Holm trong từng dataset.
- Hạn chế phương pháp: đây không phải bootstrap studentized HAC của Ledoit–Wolf (2008); percentile CI có thể lệch nhẹ. **Nguồn còn thiếu trong project:** DeMiguel–Garlappi–Uppal (2009), Jobson–Korkie (1981), Memmel (2003), Ledoit–Wolf (2008), Politis–Romano (1992) — công thức theo hiểu biết chuẩn, chưa đối chiếu bản PDF.

## 2. Kết quả (b = 12) — `tables/table1_sharpe_tests.csv`
| Dataset | NC vs | Δ m/σ | CI 95% | p bootstrap | p JK–M | p Holm(8) |
|---|---|---|---|---|---|---|
| FF48 | EW | +0.120 | [−0.085, 0.336] | 0.252 | 0.277 | 1.00 |
| FF48 | GMV | −0.062 | [−0.177, 0.036] | 0.252 | 0.196 | 1.00 |
| FF48 | IVP | +0.097 | [−0.098, 0.303] | 0.340 | 0.363 | 1.00 |
| FF48 | S-GMV | −0.079 | [−0.206, 0.038] | 0.196 | 0.095 | 1.00 |
| FF100 | EW | +0.079 | [−0.090, 0.261] | 0.375 | 0.310 | 1.00 |
| FF100 | GMV | −0.048 | [−0.175, 0.055] | 0.408 | 0.357 | 1.00 |
| FF100 | IVP | +0.047 | [−0.108, 0.207] | 0.553 | 0.519 | 1.00 |
| FF100 | S-GMV | −0.046 | [−0.175, 0.055] | 0.423 | 0.366 | 1.00 |

**Không có chênh lệch nào có ý nghĩa ở 5%**, kể cả trước hiệu chỉnh và ở mọi độ dài khối (`table2_block_sensitivity.csv`, `figures/fig01_sharpe_diff_ci`). Không thể kết luận mô hình NC tốt hơn EW/IVP hay kém hơn GMV/S-GMV.

## 3. Hiệu năng thuật toán (mô tả) — `tables/table3_irfbsm_relaxed_vs_original.csv`
Relaxed vs IRFBSM gốc, chỉ cặp cùng official (30/30 ở mọi dòng; tỷ lệ đạt 100% cả hai):

| Dataset | Dừng | Giảm vòng TB / trung vị / SD | Min–Max | P10–P90 | T/H/T | n_B trung vị gốc → relaxed |
|---|---|---|---|---|---|---|
| FF48 | 1e-5 | 6.78 / 6.49 / 2.26 % | 2.86–11.92 | 4.47–9.55 | 30/0/0 | 6016 → 5689 |
| FF48 | 1e-8 | 6.90 / 6.57 / 2.25 % | 3.10–11.98 | 4.48–9.74 | 30/0/0 | 13784 → 13020 |
| FF100 | 1e-5 | 6.03 / 5.85 / 3.26 % | 0.07–11.33 | 2.59–10.99 | 30/0/0 | 15693 → 14791 |
| FF100 | 1e-8 | 6.17 / 6.19 / 3.33 % | 0.07–11.70 | 2.59–11.12 | 30/0/0 | 63139 → 59185 |

n_B và n_prox giảm cùng tỷ lệ với số vòng (mỗi vòng 2 B, ~1.33 prox tính cả kiểm tra dừng). 30 cửa sổ có train chồng lấn (48/60 tháng) nên **không coi là 30 quan sát độc lập**; không làm suy luận thống kê cho mức giảm vòng. Timing: FF48 đo tuần tự (tham khảo), FF100 phần lớn 10 worker (chỉ tham khảo).

## 4. Tái lập / kiểm thử
`.venv/bin/python -B experiments/stage8_runner.py --part c --config configs/stage_08c.json`; test trong `tests/test_stage8cde.py`, log `docs/reviews/stage_08_tests.txt`.

## Đính chính 9A (2026-12-11, xem `docs/reviews/stage_09a.md`)
- Lời gọi toán tử: IRFBSM/relaxed dùng 2 B + 1 prox chính mỗi vòng; tính cả kiểm tra dừng Case 3 là ≈3 B + 2 prox (không phải “2 B, ~1.33 prox”). Cột n_B trong bảng 8C là n_B_total.
- Thứ hạng m/σ chính xác **có thay đổi**: FF100 fill-zero GMV > S-GMV ở 0–25 bps nhưng S-GMV > GMV ở 50 bps; FF100 loại thiếu S-GMV ≥ GMV. Bất biến: mô hình NC luôn hạng 3, trước IVP và EW.
- Công thức phí là quy ước xấp xỉ; bỏ phát biểu cận sai số (c·τ)² chưa được chứng minh.
- Timing FF48 (GĐ6, tuần tự): giảm wall TB/trung vị 6.19%/5.54% tại 1e-5, 16/14/0 (±5%).
