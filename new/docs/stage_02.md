# GĐ2 (đợt NEW) — Thực nghiệm chính FF48 và FF100

**Trạng thái: REVIEW · 2026-12-12.** Người dùng duyệt GĐ1 và cho phép GĐ2. Chưa triển khai GĐ3.

## 1. Phạm vi

- W01–W30 trên FF48 và FF100. Mỗi cửa sổ chạy 6 solver × {successive, vip}, tổng 720 lượt, cộng Brodie’s Alg. (60 lượt LARS), Naive và nghiệm tham chiếu.
- Giữ nguyên D1–D12. Không đổi tham số sau khi có kết quả.
- Không sửa code cũ, dữ liệu gốc hay kết quả lịch sử. Mọi đầu ra nằm dưới `new/`.

## 2. File tạo/sửa

- **Mới:** `new/src/run_main.py` (runner có checkpoint/resume và hash), `new/src/report_gd2.py` (bảng, hình, phân tích, chỉ đọc kết quả).
- **Kết quả:** `new/results/{FF48,FF100}/gd2_20261212/` gồm `config.json`, `manifest.json`, `complete.json`, `checkpoints/`, `windows.csv`, `runs.csv`, `weights.csv.gz`, `returns_oos.csv`, `history.csv.gz` (W30, vip), `reference.csv`, `timing_protocol.json`, `checks.json` và `analysis/*.csv`.
- **Bảng** (`new/report_assets/tables/`, CSV + LaTeX booktabs): T01–T05, T10–T13. **Hình** (`new/report_assets/figures/`, PDF + PNG 300 DPI + CSV): H01–H04.
- **Log:** `new/logs/gd2_tests_{old,new}.txt`, `gd2_20261212.log`, `gd2_report.log`.

## 3. Lệnh và kiểm thử

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m unittest discover -s tests -v      # 195 OK
.venv/bin/python -B -m unittest discover -s new/tests -t . -v                                                          # 10 OK
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m new.src.run_main --run-id gd2_20261212 --workers 4   # [--resume]
.venv/bin/python -B -m new.src.report_gd2 --run-id gd2_20261212
```

- Bộ test chạy một lần trước thực nghiệm: 205 pass (195 cũ, 10 mới), 0 fail/skip. `git status` không đổi ngoài `new/`.
- Thời gian chạy 769 s với 4 worker.
- Lưu ý: manifest hash code được tính lúc khởi chạy. `report_gd2.py` được viết và sửa sau đó, nên muốn `--resume` run này thì cần run-id mới.

## 4. Điều kiện đo thời gian

- CPU là trung vị 3 lần `process_time`, đo trong solver: vòng lặp, kiểm tra dừng và một lần chẩn đoán cuối.
- 4 tiến trình chạy đồng thời, mỗi tiến trình ghim một P-core (CPU 0, 2, 4, 6) của i5-12500H, BLAS 1 luồng. Không ghim luồng HT anh em; các tiến trình dùng chung L3/băng thông bộ nhớ; turbo có thể dao động.
- Không tính đọc dữ liệu, nghiệm tham chiếu, phép chiếu x_raw, Brodie/Naive và lượt ghi lịch sử.
- Độ lệch giữa 3 lần đo: lớn nhất 1.94× (FF48 W19, IRFBSM-họ, `vip`) và 1.11× trên FF100. Do đó CPU chỉ là chỉ tiêu tham khảo; kết luận hiệu năng dựa trên số vòng và số lần gọi B/prox.

## 5. Hiệu năng tính toán

| Bộ | Tiêu chuẩn | FBM | MFBSM-Tseng | MFBSM-Tseng-LS | RFBSM | IRFBSM | IRMFBFM nới lỏng |
|---|---|---:|---:|---:|---:|---:|---:|
| FF48 | successive: vòng TB / CPU TB | 607 / 0.125 | 1061 / 0.235 | 874 / 0.613 | 1861 / 0.429 | 1737 / 0.411 | 1645 / 0.396 |
| FF48 | vip: vòng TB / CPU TB | 526 / 0.230 | 1549 / 0.705 | 1297 / 1.234 | 2246 / 1.053 | 2048 / 0.971 | 1908 / 0.918 |
| FF100 | successive: vòng TB / CPU TB | 1868 / 0.484 | 3017 / 0.836 | 2219 / 1.939 | 4719 / 1.380 | 4463 / 1.326 | 4303 / 1.287 |
| FF100 | vip: vòng TB / CPU TB | 1504 / 0.821 | 3943 / 2.254 | 4291 / 5.008 | 6090 / 3.519 | 5574 / 3.231 | 5254 / 3.074 |

- **Trạng thái.** Cả 720/720 lượt đạt điều kiện dừng; không có max_iter hay lỗi tính toán.
- **Tối ưu.** Với `vip`, 360/360 lượt đạt kiểm tra tối ưu (r_VIP<1e−5). Với `successive`, chỉ FBM đạt (30/30 mỗi bộ), cộng thêm IRFBSM ở FF100 W30 (1/30). Các lượt còn lại vẫn được giữ, kèm cờ `optimal_verified=False`; r_VIP trung vị nằm trong 1.9e−5–1.4e−4.
- **Khả thi.** Với `successive`, MFBSM-Tseng khả thi (r_feas<1e−5) ở 1/30 (FF48) và 5/30 (FF100) cửa sổ; MFBSM-Tseng-LS ở 0/30; IRMFBFM nới lỏng ở FF100 29/30 (r_feas lớn nhất 1.23e−5). Trọng số dùng P_C(x_raw) luôn khả thi; độ hiệu chỉnh ≤1.8e−4.
- **Thứ hạng.** FBM ít vòng nhất ở mọi cấu hình, nhờ cỡ bước cố định 1.99/L hợp lệ vì B là 1/L-cocoercive. IRMFBFM nới lỏng ít vòng nhất trong họ RFBSM/IRFBSM nhưng nhiều vòng hơn FBM và MFBSM-Tseng ở cả hai bộ. Với `vip`, nó cũng nhiều vòng hơn MFBSM-Tseng-LS, dù CPU thấp hơn MFBSM-Tseng-LS.
- **Hồi quy.** Số vòng FF48 trùng 360/360 với run GĐ6 cũ. FF100 không so được vì D1 đổi universe.

### Đóng góp của nới lỏng so với IRFBSM gốc (30 cửa sổ ghép cặp)

Mức giảm = 100·(IRFBSM − IRMFBFM nới lỏng)/IRFBSM. Hòa về số vòng là bằng nhau; hòa về CPU là |giảm| ≤ 5%.

| Bộ | Tiêu chuẩn | Chỉ tiêu | TB | Trung vị | Min | Max | Thắng/Hòa/Thua |
|---|---|---|---:|---:|---:|---:|---|
| FF48 | successive | số vòng | 5.24% | 5.26% | 2.72% | 8.56% | 30/0/0 |
| FF48 | successive | CPU | 3.54% | 4.23% | −8.86% | 11.66% | 12/16/2 |
| FF48 | vip | số vòng | 6.78% | 6.49% | 2.86% | 11.92% | 30/0/0 |
| FF48 | vip | CPU | 5.16% | 6.85% | −56.1% | 14.95% | 23/6/1 |
| FF100 | successive | số vòng | 3.65% | 3.04% | −0.20% | 11.01% | 29/0/1 |
| FF100 | successive | CPU | 2.95% | 2.52% | −1.12% | 11.74% | 6/24/0 |
| FF100 | vip | số vòng | 5.85% | 5.18% | −0.18% | 11.16% | 29/0/1 |
| FF100 | vip | CPU | 5.17% | 4.93% | −0.31% | 12.78% | 15/15/0 |

- Số lần gọi B và prox giảm cùng tỷ lệ với số vòng; chi phí mỗi vòng không đổi.
- **Trường hợp bất lợi:**
  - FF100 W6: tăng 0.20% (successive) và 0.18% (vip) số vòng.
  - FF48 W19 (vip): CPU tăng 56%. Đây là nhiễu đo; số vòng vẫn giảm, và 3 lần đo lệch tới 1.94×.
- Mức giảm khiêm tốn (TB 3.7–6.8%). Dãy μ_k giảm nhanh nên tác động chủ yếu đến ở các vòng đầu.

## 6. Chất lượng nghiệm

- **Nghiệm tham chiếu** (CLARABEL, SLSQP đối chiếu): KKT ≤3.0e−10, hai bộ giải lệch ≤6.4e−9.
- **FF100.** N=96–100 (D1), rank 60 ở cả 30 cửa sổ. Rank<N không chứng minh nghiệm không duy nhất và cũng không chứng minh duy nhất. Hai bộ giải độc lập trùng tới 6.4e−9 và Brodie trùng tới 2.5e−5; điều này nhất quán với nghiệm duy nhất nhưng chưa phải chứng nhận.
- **Brodie.** KKT đạt 30/30 mỗi bộ (lớn nhất 1.9e−9). Khoảng cách L1 tới tham chiếu ≤1.4e−7 (FF48) và ≤2.5e−5 (FF100). Cần 5–32 điểm gãy, CPU TB ~0.005–0.01 s.
- **Objective gap của x_raw.**
  - `vip`: ≤8.7e−9 (FF48) và ≤1.15e−7 (FF100).
  - `successive`: ≤3.4e−6 (Tseng, FF48); họ IRFBSM ≤3.6e−7.
- **KKT theo ngưỡng support.** Với ngưỡng mặc định 1e−9, KKT tương đối của nghiệm xấp xỉ lên tới ~0.4, vì các trọng số dương rất nhỏ (≤1e−5, tối đa 21–34 tài sản) bị tính vào support. Với ngưỡng 1e−6/1e−5, mọi nghiệm `vip` có KKT ≤1.3e−3 và dual feasibility 0. Riêng MFBSM-Tseng `successive` FF48 vẫn 0.30–0.44, phù hợp với r_VIP lớn (≤1.4e−3). Do đó đánh giá chất lượng ưu tiên r_VIP và objective gap; KKT phải nêu kèm ngưỡng support (`analysis/kkt_support_summary.csv`).

## 7. Hiệu quả tài chính ngoài mẫu (buy-and-hold 12 tháng, 360 tháng)

| Bộ | Phương pháp | successive m / σ / m/σ | vip m / σ / m/σ |
|---|---|---|---|
| FF48 | IRMFBFM nới lỏng | 12.13% / 11.85% / 1.024 | 12.13% / 11.85% / 1.024 |
| FF48 | Brodie’s Alg. | 12.13% / 11.85% / 1.024 | (như bên trái) |
| FF48 | Naive | 14.22% / 15.53% / 0.916 | (như bên trái) |
| FF100 | IRMFBFM nới lỏng | 15.59% / 14.59% / 1.068 | 15.59% / 14.60% / 1.068 |
| FF100 | Brodie’s Alg. | 15.59% / 14.61% / 1.067 | (như bên trái) |
| FF100 | Naive | 16.41% / 16.66% / 0.985 | (như bên trái) |

- Các danh mục từ mô hình có m/σ cao hơn Naive ở toàn kỳ, nhưng lợi suất năm thấp hơn khoảng 0.8–2.1 điểm %.
- Theo giai đoạn 5 năm, Naive có m/σ cao hơn ở FF48 07/1991–06/2006 (ba giai đoạn) và FF100 07/1976–06/1981. Chưa kiểm định, nên chưa kết luận ý nghĩa thống kê.
- **Ảnh hưởng dung sai** (`analysis/tolerance_effect.csv`):
  - Trọng số lệch tham chiếu tối đa 0.3–0.6% (FF48) và 2.0–3.5% (FF100). L1 tối đa 0.08 với IRFBSM-họ `successive` trên FF100.
  - m/σ toàn kỳ lệch so với danh mục tham chiếu ≤2.1e−4 (FF48) và ≤1.8e−3 (FF100).
  - Chênh lệch m/σ giữa IRMFBFM nới lỏng và Brodie (FF100: +6.5e−4 với vip, +1.5e−3 với successive) chủ yếu do dung sai, không phải ưu thế của thuật toán. Sáu solver giải cùng bài toán nên có hiệu quả tài chính gần như trùng nhau; khác biệt nhỏ hơn mức có ý nghĩa kinh tế.
- **Số tài sản** (H01/H03, ngưỡng |x|>1e−5, tiêu chuẩn successive):
  - FF48: IRMFBFM nới lỏng, IRFBSM và Brodie trùng nhau ở cả 30 kỳ, TB 8.33.
  - FF100: IRMFBFM nới lỏng và IRFBSM TB 7.77; Brodie TB 7.60.
  - Naive luôn có N tài sản nên không vẽ.
  - Chuẩn l1 là hằng số trên C, nên không gán tính thưa cho chuẩn l1; tính thưa đến từ ràng buộc không âm.

## 8. Không rò rỉ và toàn vẹn dữ liệu

- **Không rò rỉ (cấu trúc).** Ở cả 60 cửa sổ, khi thay toàn bộ test bằng số ngẫu nhiên và đánh dấu sentinel test, universe và R_train không đổi.
- **Không rò rỉ (giải lại).** Ở W30 của mỗi bộ, giải lại cho trọng số trùng tuyệt đối (IRMFBFM nới lỏng ở hai tiêu chuẩn, Brodie).
- **Chuỗi OOS.** Mỗi (phương pháp, tiêu chuẩn) có đủ 360 tháng liên tục, không trùng. Khóa (cửa sổ, phương pháp, tiêu chuẩn) duy nhất.

## 9. Hạn chế và vấn đề tồn tại

1. CPU đo song song, chỉ để tham khảo; không có so sánh tuần tự (không yêu cầu).
2. Ngưỡng 1e−5 làm trọng số FF100 lệch tới 3.5%. Kiểm định Sharpe ở GĐ3 giữa IRMFBFM nới lỏng và Brodie sẽ chủ yếu phản ánh dung sai.
3. Naive toàn kỳ FF48 là 0.916 (buy-and-hold), khác 0.902 của bản cũ (cố định trọng số tháng). Đây là do đổi quy ước D2, không phải lỗi.
4. Ở H04 (FF100 W30), một số đường phần dư rơi đột ngột ở vòng cuối. Đây là dữ liệu thật, không làm trơn; có thể do tập active ổn định tại vòng dừng.
5. D12: vẫn chờ PDF Jobson–Korkie (1981) và Memmel (2003) cho GĐ3.

## 10. Nghiệm thu và đề xuất

**Đạt:**
- Đủ 720 lượt cùng Brodie và Naive, đủ 360 tháng.
- Các trạng thái được tách riêng: stop_met, optimal, feasible, max_iter, lỗi.
- Brodie đạt KKT, không rò rỉ, hồi quy FF48 khớp.
- Có đủ T01–T05, T10–T13 và H01–H04.

**Đề xuất GĐ3 (chưa thực hiện):**
- Kiểm định JK–Memmel và LW 2008 cho IRMFBFM nới lỏng so với Brodie và Naive, trên hai bộ và hai tiêu chuẩn, dùng chuỗi `returns_oos.csv`.
- Turnover, utility trước/sau phí (D9).
- Độ nhạy c, p: 30 cửa sổ × 2 bộ.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 2. Tôi chưa triển khai Giai đoạn 3.
