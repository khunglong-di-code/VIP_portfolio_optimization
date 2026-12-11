# Giai đoạn 8 — Tổng hợp (8A–8E)

Trạng thái: **REVIEW**. 8A SKIPPED (người dùng); 8B đã duyệt; 8C, 8D, 8E và tổng hợp chờ duyệt. Kiểm thử: **183 test OK** (`docs/reviews/stage_08_tests.txt`; 161 cũ + 7 (8B) + 15 (8C–E)). Chi tiết: `stage_08b.md`, `stage_08c.md`, `stage_08d.md`, `stage_08e.md`.

## 1. Hiệu năng thuật toán (IRFBSM relaxed mu c=.5,p=1.1 vs IRFBSM gốc)
| Nguồn | Quy ước % | Kết quả |
|---|---|---|
| GĐ3 VI tổng hợp (evaluation) | trung vị % giảm vòng từng cặp, cùng đạt ngưỡng | main giảm vòng ở phần lớn ca; wall giảm 3.76% (trong biên nhiễu ±5%), CPU ~0% |
| GĐ6 FF48 Case3 1e-5 / 1e-8 | TB / trung vị % giảm vòng, 30 cặp official | 6.78 / 6.49 và 6.90 / 6.57; 30/0/0; n_B giảm 6.5% |
| GĐ7 FF100 Case3 1e-5 / 1e-8 | như trên | 6.03 / 5.85 và 6.17 / 6.19; 30/0/0; n_B giảm 5.9–6.2% |
| GĐ8D độ nhạy (5 cửa sổ) | trung vị % giảm vòng | c=.5,p=1.1: 4.9% (FF48), 5.8% (FF100); c↑ hoặc p↓ ⇒ giảm nhiều hơn; p≥2 ≈0, có lúc tăng vòng |

- Tỷ lệ đạt chuẩn Case3: 100% cả 6 thuật toán, FF48 và FF100. r_VIP < 1e-5 (hoặc 1e-8) theo định nghĩa dừng.
- **FBM vẫn ít vòng nhất** (FF100 ~3.5× ít hơn relaxed); relaxed chỉ cải thiện so với IRFBSM gốc, không phải nhanh nhất.
- Timing: FF48 tuần tự (tham khảo, relaxed nhanh hơn IRFBSM khoảng tương ứng số vòng nhưng nhiễu); FF100 phần lớn 10 worker ⇒ không dùng làm bằng chứng thời gian.
- Các % ở GĐ3 (trung vị % từng cặp trên VI tổng hợp) và GĐ6–7 (TB/trung vị trên 30 cửa sổ chồng lấn) không gộp với nhau.
- Không có chứng minh hội tụ cho biến thể; cấu hình chính thuộc nhóm A (mu_eff_upper .733).

## 2. Hiệu quả tài chính (360 tháng OOS, m/σ không trừ risk-free)
| | FF48 m/σ | FF48 wealth | FF100 m/σ | FF100 wealth |
|---|---|---|---|---|
| Mô hình NC | 1.022 | 30.3 | 1.058 | 73.1 |
| EW | 0.902 | 45.8 | 0.979 | 82.3 |
| GMV | 1.083 | 34.7 | 1.106 | 81.2 |
| IVP | 0.925 | 46.3 | 1.011 | 86.6 |
| S-GMV | 1.101 | 37.0 | 1.104 | 75.5 |
| NC sau 50 bps | 0.980 | 26.3 | 1.013 | 60.6 |

- Kiểm định (8C, bootstrap khối ghép cặp b=12, B=10 000, Holm): **không chênh lệch nào có ý nghĩa 5%** (p thô 0.20–0.55; Holm = 1). JK–Memmel cho kết luận tương tự.
- Sau phí (8E): thứ hạng không đổi ở 0–50 bps; NC có turnover cao nhất (0.93 / 1.25 mỗi năm) nên mất nhiều nhất (wealth −13% / −17% ở 50 bps).
- Dữ liệu thiếu FF100: loại tài sản thiếu trong train làm m/σ NC 1.058→1.068, GMV 1.106→1.087; kết luận định tính không đổi nhưng khoảng cách nhạy với chính sách.

## 3. Kết luận được dữ liệu hỗ trợ
1. Số vòng lặp/chi phí toán tử: relaxed mu giảm ~6% so với IRFBSM gốc, nhất quán 60/60 cửa sổ thực; nhưng FBM nhanh hơn cả hai.
2. Thời gian tính toán: chưa có bằng chứng chính thức (FF100 đo song song; GĐ3 trong biên nhiễu).
3. Chất lượng nghiệm: 6 thuật toán cùng hội tụ về nghiệm tham chiếu (gap ≤ 8.5e-8), nên khác biệt tài chính giữa chúng không đáng kể — cải tiến thuật toán **không** cải tiến mô hình tài chính.
4. Mô hình tài chính: m/σ cao hơn EW/IVP, thấp hơn GMV/S-GMV, wealth thấp nhất; **không có chênh lệch m/σ nào có ý nghĩa thống kê** ⇒ không kết luận mô hình vượt trội.

## 4. Vấn đề tồn tại
- Tài liệu nguồn cho 8B/8C (Ledoit–Wolf 2004/2008, Jobson–Korkie, Memmel, DeMiguel 2009, Politis–Romano) chưa có trong project.
- Phương pháp kiểm định 8C được triển khai cùng lượt trình bày theo yêu cầu người dùng; cần người dùng xác nhận.
- Chính sách test-thiếu trong 8E (ghi 0) và các cửa sổ 8D là lựa chọn mặc định cần xác nhận.
- `complete.json` của run GĐ7 ghi stage 6 (giữ nguyên); các run GĐ8 ghi đúng 8B/8C/8D/8E.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 8 (8C, 8D, 8E VÀ TỔNG HỢP). TÔI CHƯA TRIỂN KHAI GIAI ĐOẠN 9.

## Đính chính 9A (2026-12-11, xem `docs/reviews/stage_09a.md`)
- Lời gọi toán tử: IRFBSM/relaxed dùng 2 B + 1 prox chính mỗi vòng; tính cả kiểm tra dừng Case 3 là ≈3 B + 2 prox (không phải “2 B, ~1.33 prox”). Cột n_B trong bảng 8C là n_B_total.
- Thứ hạng m/σ chính xác **có thay đổi**: FF100 fill-zero GMV > S-GMV ở 0–25 bps nhưng S-GMV > GMV ở 50 bps; FF100 loại thiếu S-GMV ≥ GMV. Bất biến: mô hình NC luôn hạng 3, trước IVP và EW.
- Công thức phí là quy ước xấp xỉ; bỏ phát biểu cận sai số (c·τ)² chưa được chứng minh.
- Timing FF48 (GĐ6, tuần tự): giảm wall TB/trung vị 6.19%/5.54% tại 1e-5, 16/14/0 (±5%).
