# Giai đoạn 7 — Thực nghiệm FF100 chính thức (W1–W30)

Trạng thái: **REVIEW** (chưa được phê duyệt). Run-id: `stage07_ff100_20261211`.

## 1. Mục tiêu và phạm vi
- FF100, 30 cửa sổ (train 60 / test 12 / stride 12, OOS 1976-07..2006-06), 6 thuật toán × {case1 1e-5, case2 1e-5, case3 1e-5 (chính), case3 1e-8} = **720/720 cấu hình hoàn thành**, 3 lần đo lấy trung vị, max_iter 100000.
- Giữ nguyên toàn bộ tham số/mô hình/tham chiếu GĐ6 (không tune trên FF100); điền 0 sentinel; không chạy FF48/FF10/SA-IFB; không triển khai GĐ8.

## 2. File
Tạo: `configs/stage_07.json` (giống `stage_06.json` trừ `stage`, `datasets=["FF100"]`, `scope`), `tests/test_stage7.py` (5 test), `experiments/parallel_stage.py` (launcher 10 worker theo yêu cầu người dùng; mỗi worker kiểm tra hash qua `prepare(resume=True)`), `docs/reviews/stage_07.md`, `docs/reviews/stage_07_tests.txt`, `results/stage07_ff100_20261211/`.
Sửa: `experiments/analyze_stage6.py` (tổng quát dataset, `--root`, thêm table11/12 và chứng nhận tính duy nhất; đã kiểm tra bảng 1–10 GĐ6 tái tạo trùng byte-for-byte trên bản sao, output GĐ6 không bị đụng), `experiments/README_stage_06.md` (mục GĐ7), `docs/PROGRESS.md`, `AGENTS.md`.
Giữ nguyên: 6 file thuật toán, `stopping_criteria.py`, `portfolio_model.py`, test cũ, dữ liệu gốc, kết quả GĐ3–6.

## 3. Tái lập
```bash
.venv/bin/python -B experiments/parallel_stage.py --config configs/stage_07.json --run-id stage07_ff100_20261211 --workers 10
# chạy lại cùng lệnh để resume: mỗi worker gọi prepare(resume=True), kiểm tra hash, bỏ qua row.json đã có
.venv/bin/python -B experiments/analyze_stage6.py --run-id stage07_ff100_20261211
.venv/bin/python -B -m unittest discover -s tests -v
```
Resume kiểm tra hash config/dữ liệu/mã; checkpoint `runs/<id>/row.json` ghi cuối cùng.

## 4. Kiểm thử và toàn vẹn
- 161 test OK (156 cũ + 5 mới), log `docs/reviews/stage_07_tests.txt`.
- 0 max_iter, 0 lỗi số học. Tham chiếu: KKT ≤ 2.6e-10, CLARABEL/SLSQP lệch ≤ 1.8e-8, gradient FD ≤ 3.1e-10, chiếu khả thi ≤ 2.1e-15; CLARABEL được chọn 26, SLSQP 4.
- `complete.json` ghi `"stage": 6` do runner hardcode (không sửa để giữ hash mã); run-id và config xác định đúng GĐ7.

## 5. Hiệu năng (số vòng trung bình / trung vị)
| Thuật toán | Case3 1e-5 | Case3 1e-8 |
|---|---|---|
| FBM | 1493 / 1417 | 5896 / 5533 |
| Tseng | 4139 / 3848 | 13020 / 12200 |
| Tseng_LS | 4427 / 4263 | 11230 / 10550 |
| RFBSM | 6038 / 5724 | 23930 / 22820 |
| IRFBSM | 5530 / 5230 | 21930 / 21050 |
| IRFBSM_relaxed_mu | 5210 / 4930 | 20540 / 19730 |

Official: Case3 180/180 ở cả hai tol; Case1 chỉ FBM 30/30 (còn lại dừng sớm, r_vi tới 1.4e-4); Case2 0/180 (dừng 0 vòng vì x0=1/N khả thi — ghi nhận, không coi là tối ưu).

**Ghép cặp relaxed vs IRFBSM:** giảm vòng 1e-5 TB 6.03%, trung vị 5.85% (0.07%–11.33%), 30/0/0; 1e-8 TB 6.17%, trung vị 6.19%, 30/0/0. CPU 1e-5 TB −0.61%, trung vị 5.51%, 18/6/6; wall 1e-5 trung vị 5.51%, 17/7/6; 1e-8 wall TB 5.33%, 15/5/10.

**Hạn chế đo thời gian (quan trọng):** W1–W3 và 22/24 cấu hình W4 đo tuần tự; phần còn lại đo với 10 worker song song. Thời gian/vòng khi song song chậm ~2× (vd IRFBSM 0.92 vs 0.44 ms) và rất nhiễu (min −143%). **Chỉ số vòng là đáng tin; số liệu thời gian GĐ7 không dùng để kết luận.** Đề xuất đo lại thời gian tuần tự nếu cần.

## 6. Tài chính (360 tháng, Case3 1e-5)
6 thuật toán: lợi suất năm 0.1548–0.1549, vol 0.1463–0.1464, m/σ 1.058, wealth 73.1–73.2 (trùng tham chiếu). 1/N: 0.1620 / 0.1655 / 0.979 / 82.3. Active TB 7.8–7.9 (4–13), HHI ~0.24; turnover mục tiêu ~1.03/năm, giao dịch ~1.25/năm (1/N 0.27). Chênh 1e-5 vs 1e-8: Sharpe ≤ 2.8e-4, wealth ≤ 0.08, ||Δx|| ≤ 0.025; objective gap ≤ 8.5e-8 (1e-5), ≤ 1e-13 (1e-8).
KKT: với ngưỡng support ≥ 1e-6, stat ≤ 1.1e-3 (1e-5) / 1.1e-6 (1e-8); ngưỡng ≤ 1e-9 cho stat lớn giả do phần tử cỡ tol.

## 7. Dữ liệu thiếu và tính duy nhất
- Ô điền 0 (train+test): W1 36+0, W2 36+12, W3–W5 48+0, W6–W7 12+0, W8–W23 0, W24 0+24, W25 24+28, W26 52+12, W27 64+12, W28 76+12, W29 88+0, W30 64+0; tài sản: ME7 BM10, ME10 BM8, ME10 BM9, BIG HiBM (`tables/table11_missing_and_uniqueness.csv`).
- **Rủi ro:** nghiệm tham chiếu đặt tỷ trọng lớn vào tài sản có ô điền 0 (tới 0.45 ở W30, 0.40 W1, 0.37 W28) — kết quả tài chính các cửa sổ này phụ thuộc chính sách điền 0.
- rank(R_train)=60<100 ở mọi cửa sổ, nhưng cả 30 cửa sổ có face nullity 0 và bù chặt ⇒ **nghiệm được chứng nhận duy nhất** (support 4–12). Table12: RMSE trong mẫu so với tham chiếu ≤ 2.9e-4 (1e-5), ≤ 3e-7 (1e-8).

## 8. So với FF48 (GĐ6)
Giảm vòng relaxed: FF48 6.78%/6.90% vs FF100 6.03%/6.17%, đều 30/0/0. FBM ít vòng nhất ở cả hai (FF100 ~3.5× ít hơn relaxed). m/σ tối ưu cao hơn 1/N ở cả hai (FF48 1.022 vs 0.902; FF100 1.058 vs 0.979) nhưng 1/N có lợi suất và wealth cao hơn.

## 9. Tiêu chí nghiệm thu
Đạt: 720/720, cùng schema/bảng/hình GĐ6 (table1–12, fig01–13 PNG/PDF), không che thất bại, tham chiếu độc lập, test pass. Chưa đạt: số liệu thời gian chính thức (do chạy song song).
Đề xuất GĐ8 (chưa thực hiện): đo lại thời gian tuần tự FF100 nếu cần; benchmark GMV/IVP/S-GMV trên FF48+FF100 (công thức chờ duyệt); độ nhạy c,p và kiểm định Sharpe.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 7. TÔI CHƯA TRIỂN KHAI GIAI ĐOẠN TIẾP THEO.
