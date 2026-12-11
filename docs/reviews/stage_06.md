# Báo cáo Giai đoạn 6 — Thực nghiệm FF48 toàn kỳ (W1–W30)

Ngày 2026-12-11 (Asia/Saigon). Run: `results/stage06_ff48_20261211/` (36 MiB). Cấu hình: `configs/stage_06.json`.
Trạng thái: **REVIEW**. Đã hoàn tất và kiểm thử; chưa được người dùng phê duyệt.

## 1. Phạm vi

Người dùng phê duyệt Giai đoạn 5 và cho phép thực hiện duy nhất Giai đoạn 6 qua văn bản “PHÊ DUYỆT GIAI ĐOẠN 5 — TRIỂN KHAI GIAI ĐOẠN 6”.

Đã chạy **FF48, 30 cửa sổ × 4 cấu hình dừng × 6 thuật toán = 720 cấu hình**. Mỗi cấu hình đo 3 lần và lấy trung vị wall/CPU.

Không chạy: FF100, FF10, SA-IFB, Giai đoạn 7. Không sửa 6 file thuật toán, `stopping_criteria.py`, `portfolio_model.py`, test cũ, dữ liệu hay output của các giai đoạn trước. Không cài dependency mới, không commit/push.

## 2. File tạo/sửa

| File | Nội dung |
|---|---|
| `configs/stage_06.json` | Cấu hình GĐ5 với `datasets=["FF48"]`, đủ 30 cửa sổ. Cửa sổ đại diện W1/W15/W30 được chọn trước khi chạy. Ngưỡng KKT support {1e-12, 1e-9, 1e-6, 1e-5}. Quy tắc ghép cặp. |
| `experiments/portfolio_stage6.py` | Runner tái sử dụng `run_one` (GĐ5) và `model_checks`/`solver_call` (GĐ4). Checkpoint theo từng cấu hình, `--resume` có kiểm tra hash config/dữ liệu/mã, không ghi đè. Gom CSV từ checkpoint. |
| `experiments/analyze_stage6.py` | Kiểm tra toàn vẹn (720 cấu hình, 30 cửa sổ/cặp, 30 nghiệm tham chiếu). Tạo bảng 1–10 và hình 1–13 chỉ từ CSV/NPZ. |
| `experiments/README_stage_06.md` | Hướng dẫn tái lập và resume. |
| `tests/test_stage6.py` | 7 test: cấu hình khớp GĐ5, resume bỏ qua phần đã xong, resume sau gián đoạn giữa chừng, chặn khi hash khác, export tái lập, công thức và thắng/hòa/thua khi ghép cặp, không trộn Case/tol. |
| `AGENTS.md`, `docs/PROGRESS.md` | Ghi phê duyệt GĐ5, phạm vi GĐ6 và trạng thái. |

## 3. Kiểm thử và toàn vẹn

- **156 pass, 0 fail, 0 skip** (149 test cũ giữ nguyên + 7 test mới). Log ở `docs/reviews/stage_06_tests.txt`.
- `complete.json`: 720/720 cấu hình, 30 cửa sổ.
- `analyze_stage6` xác nhận: mỗi cặp (tiêu chuẩn dừng, thuật toán) có đúng 30 cửa sổ, `config_id` không trùng. Mỗi dãy lợi suất ngoài mẫu có đúng 360 tháng (1976-07..2006-06), không thiếu hay trùng tháng.
- Lịch cửa sổ và việc không rò rỉ dữ liệu được kế thừa từ các test GĐ5.
- **Kiểm chứng nghiệm tham chiếu** (30 cửa sổ, `table10_reference_checks.csv`):
  - rank(R) = 48 ở mọi cửa sổ, nên nghiệm là duy nhất.
  - Sai số KKT của nghiệm tham chiếu ≤ 3.0e-10. CLARABEL và SLSQP khớp tới ≤ 6.4e-9. Theo tiêu chí KKT, CLARABEL được chọn ở 27 cửa sổ, SLSQP ở 3.
  - Gradient so với sai phân hữu hạn: sai số ≤ 2.6e-8. L khớp eigvalsh (≤ 1.4e-15). Phép chiếu khả thi tới ≤ 1.8e-15 và không giãn.

## 4. Hiệu năng (bảng 2–5)

| Cấu hình dừng | Lượt đạt chuẩn (6 thuật toán × 30) | Ghi chú |
|---|---|---|
| Case 1, 1e-5 | FBM 30/30; năm thuật toán còn lại 0/30 | Dừng khi r_VIP còn tới 1.4e-3 (Tseng), r_feas tới 1.2e-3 |
| Case 2, 1e-5 | 0/180 | Cả 180 lượt dừng ở **0 vòng** vì x0 = 1/N khả thi; r_VIP ≤ 0.05; **không phải nghiệm tối ưu** |
| **Case 3, 1e-5 (chính)** | **180/180** | 0 max_iter, 0 lỗi tính toán |
| Case 3, 1e-8 | **180/180** | 0 max_iter, 0 lỗi tính toán |

Số vòng lặp (trung bình / trung vị / min–max) và wall time trung bình qua 30 cửa sổ:

| Thuật toán | Case 3 1e-5: vòng | wall (s) | Case 3 1e-8: vòng | wall (s) |
|---|---|---:|---|---:|
| FBM (γ=1.99/L) | 526 / 535 / 293–866 | 0.21 | 1352 / 1224 / 622–2218 | 0.55 |
| Tseng (γ=0.99/L) | 1549 / 1538 / 927–2378 | 0.65 | 3225 / 2919 / 1998–4990 | 1.37 |
| Tseng LS | 1297 / 1255 / 811–1933 | 1.13 | 2669 / 2500 / 1280–4007 | 2.35 |
| RFBSM | 2246 / 2210 / 1240–3551 | 0.96 | 5761 / 5026 / 2695–9610 | 2.47 |
| IRFBSM | 2048 / 2005 / 1114–3257 | 0.88 | 5254 / 4594 / 2452–8841 | 2.28 |
| **IRFBSM relaxed mu** | **1908 / 1896 / 1046–3098** | **0.83** | **4881 / 4340 / 2289–8195** | **2.13** |

CPU time gần như trùng wall time (1 luồng). Các bảng 2–5 có thêm: độ lệch chuẩn, số lời gọi B/prox (kể cả lời gọi cho tiêu chuẩn dừng), r_VIP, r_feas, objective gap (giữ cả giá trị âm), khoảng cách tới nghiệm tham chiếu và chi phí phép chiếu cuối.

**FBM có hiệu năng tốt nhất**, ít vòng hơn relaxed mu khoảng 3.6 lần. Trong các thuật toán có cùng cơ chế cập nhật bước thích nghi, relaxed mu là tốt nhất.

## 5. Ghép cặp IRFBSM relaxed mu và IRFBSM gốc (bảng 6)

Công thức: Reduction = 100·(orig − relaxed)/orig. Chỉ tính các cặp mà cả hai lượt đều đạt chuẩn: **30/30 cặp** ở mỗi mức tol của Case 3; Case 1/2 có 0 cặp đủ điều kiện.

| | Case 3 1e-5 | Case 3 1e-8 |
|---|---|---|
| Giảm số vòng: trung bình / trung vị | **6.78% / 6.49%** | **6.90% / 6.57%** |
| Giảm số vòng: min – max | 2.86% – 11.92% | 3.10% – 11.98% |
| Thắng / hòa / thua (số vòng) | **30 / 0 / 0** | **30 / 0 / 0** |
| Giảm CPU: trung bình / trung vị | 6.20% / 5.53% | 6.74% / 6.83% |
| Giảm wall: trung bình / trung vị | 6.19% / 5.54% | 6.72% / 6.83% |
| Giảm wall: min – max | −4.04% – 18.44% | −1.19% – 18.11% |
| Thắng / hòa / thua wall (hòa: ±5%) | 16 / 14 / 0 | 17 / 13 / 0 |

- Có cửa sổ relaxed mu chậm hơn về wall time (tới 4.0%), nhưng vẫn nằm trong biên hòa ±5%. Tất cả nằm trong `table6_paired_by_window.csv`.
- **Cơ chế** (hình 9): γ chỉ giảm trong khoảng 10 vòng đầu rồi giữ nguyên. Khi đó μ_k = c/(k+1)^p còn lớn, nên relaxed mu giữ được γ cuối cao hơn (W1: 0.64/L so với 0.58/L; W15: 0.65 so với 0.63; W30: 0.59 so với 0.52). Đây là nguồn gốc của mức giảm số vòng.

## 6. Kết quả tài chính ngoài mẫu, 360 tháng (bảng 7–8)

Quy ước: x_portfolio = P_C(x_raw); lợi suất `R_test @ x_portfolio`, tái cân bằng hàng tháng; chưa trừ chi phí giao dịch. Case 3 đủ 30/30 cửa sổ đạt chuẩn, nên độ bao phủ là 100%.

| Danh mục | Lợi suất năm | Độ biến động năm | m/σ (Sơn) | Wealth | Active TB (min–max) | HHI TB | Turnover mục tiêu/năm | Turnover giao dịch/năm |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| 6 thuật toán, Case 3 1e-5 | 0.1212–0.1213 | 0.1187 | 1.022 | 30.25–30.27 | 8.33 (4–15) | 0.302 | 0.632 | 0.925 |
| 6 thuật toán, Case 3 1e-8 | 0.1213 | 0.1187 | 1.022 | 30.27 | 8.33 (4–15) | 0.3025 | 0.633 | 0.926 |
| Nghiệm tham chiếu | 0.1213 | 0.1187 | 1.022 | 30.27 | 8.33 (4–15) | 0.3025 | 0.633 | 0.926 |
| **1/N** | **0.1405** | 0.1559 | 0.902 | **45.84** | 48 | 0.021 | 0 | 0.375 |

- **Chất lượng danh mục giữa 6 thuật toán là tương đương:** Sharpe chênh ≤ 2e-4, wealth chênh ≤ 0.02.
- **So với 1/N:** mô hình có **m/σ cao hơn** (1.022 so với 0.902) và **độ biến động thấp hơn** khoảng 24%. Tuy nhiên lợi suất năm thấp hơn (12.1% so với 14.1%) và wealth thấp hơn (30.3 so với 45.8). Turnover giao dịch cao hơn khoảng 2.5 lần mà chưa trừ phí, nên lợi thế m/σ có thể giảm khi tính chi phí. Mức chênh m/σ chưa được kiểm định thống kê (thuộc GĐ8).
- **Case 1/2 (không đạt chuẩn, chỉ để phân tích):**
  - Case 2 cho kết quả trùng hệt 1/N, vì dừng ở 0 vòng và x_portfolio = x0.
  - Case 1 cho tài chính gần với Case 3, dù các lượt chưa đạt chuẩn tối ưu.

## 7. So sánh tol 1e-5 và tol 1e-8 (bảng 9, hình 13)

- **Trọng số:** ‖x(1e-5) − x(1e-8)‖₂ trung bình 2.2e-3 và tối đa 4.5e-3 với họ FBM/RFBSM; nhỏ hơn với Tseng LS (tối đa 6.4e-4). Khoảng cách tới nghiệm tham chiếu giảm từ ≤ 4.5e-3 xuống ≤ 4.6e-6.
- **Objective gap (x_portfolio):** ≤ 7e-9 ở tol 1e-5, ≤ 1.3e-12 ở tol 1e-8.
- **Tài chính:** Sharpe chênh ≤ 2e-4, lợi suất năm chênh ≤ 2.1e-5, wealth chênh ≤ 0.02 trên 30.3. Ảnh hưởng không đáng kể.
- **Chi phí:** tol 1e-8 cần khoảng 2.1–2.6 lần số vòng so với tol 1e-5.

**Độ nhạy của chứng nhận KKT theo ngưỡng support (bảng 10):**
- Với ngưỡng ≥ 1e-6: stationarity ≤ 7.6e-4 ở tol 1e-5 và ≤ 7.3e-7 ở tol 1e-8; dual feasibility = 0; complementarity ≤ 2.6e-10.
- Với ngưỡng ≤ 1e-9: stationarity lên tới 0.38–0.42 và dual feasibility tới 0.36, ngay cả với nghiệm tham chiếu (0.0019 ở ngưỡng 1e-12). Nguyên nhân là các tỷ trọng cỡ 1e-10 đến 1e-6 bị tính vào support.
- Vì vậy chứng nhận KKT theo support nhạy với ngưỡng; báo cáo đủ cả 4 mức, không chọn riêng một ngưỡng. Thước đo khả thi/tối ưu chính vẫn là r_VIP và r_feas.

## 8. Bảng và hình

- **Bảng** `tables/`:
  - table1 tham số
  - table2–5 hiệu năng theo Case 1, Case 2, Case 3 1e-5, Case 3 1e-8
  - table6 ghép cặp (theo từng cửa sổ và tóm tắt)
  - table7 tài chính
  - table8 active/HHI/turnover (tổng và theo năm)
  - table9 so sánh hai mức tol
  - table10 độ nhạy KKT và kiểm tra nghiệm tham chiếu
- **Hình** `figures/`, mỗi hình có bản PNG và PDF (26 file):
  - fig01–03: số vòng / CPU / wall theo cửa sổ
  - fig04–06: boxplot của ba chỉ số trên
  - fig07: % giảm số vòng của relaxed mu
  - fig08: r_VIP (trục log) ở W1/W15/W30
  - fig09: lịch sử γ
  - fig10: wealth tích lũy
  - fig11: số tài sản active theo năm
  - fig12: turnover theo năm
  - fig13: so sánh hai mức tol
- Màu của mỗi thuật toán cố định ở mọi hình; relaxed mu dùng nét đậm hơn, cùng thang trục với các thuật toán khác.

## 9. Tái lập

Xem `experiments/README_stage_06.md`:

```bash
.venv/bin/python -B -m experiments.portfolio_stage6 --run-id <mới> [--resume]
.venv/bin/python -B -m experiments.analyze_stage6 --run-id <mới>
```

Thời gian chạy thực tế khoảng 45 phút. `manifest.json` lưu hash SHA-256 của config, dữ liệu và 17 file mã nguồn.

## 10. Vấn đề tồn tại

- Case 1 và Case 2 theo đúng định nghĩa của Sơn không bảo đảm tối ưu. Case 2 dừng 0 vòng ở mọi cửa sổ. Đây là hạn chế của tiêu chuẩn dừng, không phải lỗi thuật toán.
- FBM nhanh nhất. Lợi thế của relaxed mu (khoảng 6.8%) chỉ là so với IRFBSM gốc.
- Mô hình thua 1/N về lợi suất và wealth. Hơn 1/N về m/σ, nhưng chưa trừ phí giao dịch và chưa kiểm định thống kê.
- Chứng nhận KKT nhạy với ngưỡng support (mục 7).
- Đo thời gian trên máy dùng chung: phép đo được chạy song song với test ngắn trên máy 16 lõi, BLAS 1 luồng. Ảnh hưởng nhỏ nhưng đã được ghi nhận.

**Đề xuất nghiệm thu:**
- Đạt: đủ 720 cấu hình, 0 lỗi, Case 3 đạt chuẩn 100%, kiểm chứng tham chiếu đầy đủ, tái lập/resume được, không ghi đè output.
- Đề xuất duyệt GĐ6 và áp dụng nguyên giao thức này cho FF100 ở GĐ7. Lưu ý FF100 có rank 60 < 100, nên trong GĐ7 không dùng khoảng cách tới nghiệm tham chiếu làm tiêu chí duy nhất.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 6. TÔI CHƯA TRIỂN KHAI GIAI ĐOẠN TIẾP THEO.
