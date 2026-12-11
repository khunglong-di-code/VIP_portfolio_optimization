# Giai đoạn 9A — Rà soát cuối

Trạng thái: **REVIEW**. Chỉ đọc output có sẵn, không chạy solver. Script `experiments/stage9a_review.py` → `results/stage09a_review_20261211/` (4 bảng). Kiểm thử: **186 test OK** (183 cũ + 3 mới `tests/test_stage9a.py`), log `docs/reviews/stage_09a_tests.txt`.

## 1. Công thức và tham số IRFBSM
- Đã đọc `References/2021_VIP_Cholamjiak_Relax_JSC.pdf`, Algorithm 2 (trang 11/23): θ∈(0,1], μ∈(0,1), α∈[0,1), λ0>0 và điều kiện (21) θ(1−μ²)/(2−θ+μθ)² + (1−θ)/θ > α(1+α)/(1−α)²; bước (D1)–(D3) gồm w_n, y_n = J_{λnA}(w_n − λnBw_n), x_{n+1} = (1−θ)w_n + θy_n + θλn(Bw_n − By_n), λ_{n+1} = min(λn, μ||w_n−y_n||/||Bw_n−By_n||). **Khớp** `IRFBSM.py` và mục 4 AGENTS.md. Theorem 3 (hội tụ yếu) chỉ áp dụng cho μ hằng; biến thể μ+μ_k **không** được bài báo bao phủ.
- Phân loại nhóm tính lại bằng cả hai điều kiện (μ_eff_upper = 0.5 + c/2^p với k=1; C(θ,μ) giảm theo μ nên cận trên là ca xấu nhất): **0 nhãn sai** ở GĐ3 (13 cặp) và GĐ8D (20 cặp) — `table1_parameter_groups_recomputed.csv`.
- c=1, p=1.1: μ_eff_upper = 0.9665 < 1; C = 0.2635 > 0.1358 ⇒ **A**. Lưu ý: chỉ là thỏa điều kiện kiểm tra khi thay μ bằng cận trên, không phải chứng minh hội tụ. c=2,p=1.5: C = 0.172 > 0.136 nhưng μ_eff_upper = 1.207 ⇒ B (do điều kiện μ<1).

## 2. Số lời gọi toán tử (đối chiếu code + CSV)
Code: `common_libs.py` đếm n_B, n_prox trong vòng lặp chính; `stopping_criteria.ResidualTracker` đếm riêng n_B/n_prox_stopping (mỗi lần kiểm tra Case 3 gọi `fixed_point_residual` = 1 B + 1 prox; Case 1/2 không gọi) và _diagnostic (chẩn đoán cuối, bỏ qua nếu đã có giá trị tại cùng k); n_*_total = chính + stopping + diagnostic. `runs.csv` GĐ6/7 chỉ lưu n_B, n_prox, n_B_total, n_prox_total (không lưu tách stopping/diagnostic); phần tách dưới đây suy ra từ hiệu số.

| Thuật toán (Case 3) | B chính/vòng | prox chính/vòng | B tổng/vòng | prox tổng/vòng |
|---|---|---|---|---|
| FBM | 1 | 1 | ≈2 | ≈2 |
| Tseng, RFBSM, IRFBSM, relaxed | 2 | 1 | ≈3 | ≈2 |
| Tseng_LS | 4.33–4.39 | 3.33–3.39 | ≈5.33–5.35 | ≈4.33–4.35 |

n_B_total − n_B = iterations + 1 ở mọi lượt Case 3 (kiểm tra tại x0 và mỗi vòng; chẩn đoán cuối dùng lại giá trị nên = 0).
**Đính chính:** câu GĐ8C “mỗi vòng 2 B, ~1.33 prox tính cả kiểm tra dừng” **sai**. Đúng: IRFBSM/relaxed dùng 2 B + 1 prox chính mỗi vòng; tính cả kiểm tra dừng Case 3 là ≈3 B + 2 prox. Cột “n_B trung vị” trong bảng GĐ8C là **n_B_total** (6016 → 5689 FF48, …). Tỷ lệ giảm n_B_total vẫn đúng (≈ tỷ lệ giảm vòng).

## 3. Kết quả tài chính — `table3_exact_msr_ranking_by_cost.csv`
| Dataset / chính sách | 0 bps | 10 | 25 | 50 |
|---|---|---|---|---|
| FF48 fill-zero | S-GMV > GMV > NC > IVP > EW | như 0 | như 0 | như 0 |
| FF100 fill-zero | **GMV > S-GMV** > NC > IVP > EW | GMV > S-GMV | GMV > S-GMV (1.0857 vs 1.0851) | **S-GMV > GMV** (1.0665 vs 1.0653) |
| FF100 loại thiếu | S-GMV ≈ GMV (1.0870 cả hai, S-GMV hơn ở chữ số thứ 5) > NC > IVP > EW | S-GMV > GMV | S-GMV > GMV | S-GMV > GMV |

**Đính chính:** câu “thứ hạng m/σ không đổi ở mọi mức phí” (8E, tổng hợp GĐ8) **không đúng cho thứ hạng chính xác**: GMV và S-GMV đổi chỗ trên FF100 ở 50 bps (chênh 0.0012, rất nhỏ). Phát biểu đúng: ở mọi mức phí và cả hai chính sách, mô hình NC luôn đứng **thứ 3**, sau GMV/S-GMV và trước IVP, EW.
- Công thức phí: r_net = (1 − c·τ)(1 + x·r) − 1 với τ = ||x_t − w_pre||₁, phí tính trên tài sản trước giao dịch; đúng như code `stage8_tools.net_returns` và test tay. Đây là **quy ước xấp xỉ** (khối lượng giao dịch không tính lại sau khi trừ phí). **Đính chính:** bỏ câu “sai số bậc (c·τ)² ≤ 1e-4” trong 8E vì chưa chứng minh.
- Sentinel GĐ7 vs 8E (`table4_sentinel_reconciliation_ff100.csv`): GĐ7 đếm trên cả 100 tài sản; 8E loại tài sản có ô thiếu trong train ⇒ ô thiếu train trong universe = 0 theo định nghĩa. Ô thiếu test: W24 24 (tài sản ME10 BM8, BIG HiBM không thiếu trong train nên vẫn giữ — 24 ô ghi 0); W25 28 ở GĐ7, 24 trong universe, 4 thuộc tài sản đã loại; W2, W26–W28 12 ô test đều thuộc tài sản đã loại. Khớp, chênh lệch do universe thay đổi.
- Timing FF48 trong tổng hợp: thay “khoảng tương ứng số vòng” bằng số cụ thể từ GĐ6: giảm wall TB/trung vị 6.19%/5.54% (1e-5), thắng/hòa/thua 16/14/0 (±5%).

## 4. Tài liệu tham khảo
Đã có trong project và đã đọc phần liên quan: Cholamjiak–Hieu–Cho (2021) (Algorithm 2, (21), Theorem 3); DATN_NguyenTheSon.pdf (đã dùng từ GĐ0–5); SonNT_NCKH_B2026_V6.pdf (có, chỉ liên quan SA-IFB).
**Còn thiếu (cần người dùng bổ sung PDF):** Markowitz (1952); Bauschke & Combettes (2017); Brodie et al. (2009) — `Sparse and stable Markowitz portfolios`; DeMiguel, Garlappi & Uppal (2009); Ledoit & Wolf (2004); Ledoit & Wolf (2008); Jobson & Korkie (1981); Memmel (2003); tài liệu circular block bootstrap (Politis & Romano, 1992); NguyenQuangChien_DA1 (AGENTS nhắc tới). Công thức Ledoit–Wolf, JK–Memmel và bootstrap khối tròn **chưa được kiểm chứng với tài liệu gốc**; chỉ được kiểm bằng test nội bộ. Không ghi DOI/số trang cho các tài liệu này.

## 5. Có cần chạy lại không?
**Không.** Mọi đính chính là diễn giải/văn bản; số liệu gốc (CSV) đúng. Không nhãn nhóm nào sai. Các báo cáo 8C/8E/08 được bổ sung mục “Đính chính 9A”, không sửa số gốc.

## 6. Đề xuất
Phê duyệt GĐ8 kèm đính chính trên, và phê duyệt 9A; sau đó triển khai 9B. Cần người dùng bổ sung tài liệu ở mục 4 trước 9C nếu muốn trích dẫn công thức từ nguồn gốc.

ĐANG CHỜ DUYỆT PHẦN 9A. TÔI CHƯA TRIỂN KHAI PHẦN 9B.
