# GĐ3 (đợt NEW) — Kiểm định, vòng quay, độ thỏa dụng, độ nhạy c và p

**Trạng thái: REVIEW · 2026-12-12.** Người dùng duyệt GĐ2 và cho phép GĐ3. Chưa viết chương thực nghiệm (GĐ4).

## 1. Phạm vi và nguyên tắc

- Không chạy lại 720 lượt của GĐ2. Kiểm định và kinh tế chỉ dùng `returns_oos.csv` và checkpoint (trọng số, R_test) của `gd2_20261212`.
- Độ nhạy chạy 300 lượt mới và 120 lượt tái lập không đo thời gian.
- `experiment.json` giữ nguyên. Thiết lập GĐ3 ghi ở `new/configs/gd3.json`.
- **Điểm khác D9 cần ghi nhận.** Theo chỉ dẫn GĐ3, turnover chính là turnover giao dịch có trôi giá, tức ½‖x_{t+1} − x̃_t‖₁. Turnover mục tiêu (3.1) của Sơn, ½‖x_{t+1} − x_t‖₁ (bản D9 cũ), vẫn được báo cáo song song để đối chiếu. Chi phí trong utility dùng turnover giao dịch.

## 2. File

- **Mã:** `new/src/economics.py`, `sharpe_tests.py`, `run_sensitivity.py`, `report_gd3.py`. Sửa nhỏ `metrics.py` (GĐ1). `experiments/ledoit_wolf_2008.py` chỉ được đọc lại, không sửa.
- **Test:** `new/tests/test_new_gd3.py` (10 test).
- **Kết quả:**
  - `new/results/statistics/gd3_20261212/` (`sharpe_tests.csv`, `tests/*.json`, manifest)
  - `new/results/economics/gd3_20261212/` (`turnover_by_year.csv`, `utility_by_period.csv`, `utility_gain.csv`)
  - `new/results/sensitivity/gd3_20261212/` (`runs.csv`, `c_runs.csv`, `p_runs.csv`, `summary.csv`, `c_summary.csv`, `p_summary.csv`, `checks.json`, checkpoint có lịch sử γ)
- **Bảng** (`new/report_assets/tables/`): T06–T09, T14–T19 và hai bảng phụ S01/S02 (m, m/σ sau phí). **Hình:** H05, H06 (PDF, PNG, CSV).
- **Log:** `new/logs/gd3_*.txt|log`.

## 3. Lệnh và kiểm thử

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m new.src.sharpe_tests --run-id gd3_20261212      # [--resume]
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m new.src.run_sensitivity --run-id gd3_20261212 --workers 4
.venv/bin/python -B -m new.src.report_gd3 --run-id gd3_20261212
.venv/bin/python -B -m unittest discover -s tests          # 195 OK
.venv/bin/python -B -m unittest discover -s new/tests -t . # 20 OK (10 GĐ1 + 10 GĐ3)
```

- Tổng 215 test đạt, 0 fail/skip.
- Test mới bắt được một lỗi thật: thứ tự tham số của `period_economics` không khớp giữa định nghĩa và hai lời gọi. Đã sửa chữ ký trước khi sinh bảng.

## 4. Kiểm định chênh lệch m/σ (T06, T14)

**Giả thuyết.** H0: SR_a = SR_b; H1: SR_a ≠ SR_b (hai phía). Mức ý nghĩa 5%, ghi thêm 1%. SR = μ/σ của lợi suất thô tháng gộp (gross). Đây là tỷ số m/σ, **không** phải Sharpe đã trừ lãi suất phi rủi ro (dữ liệu không có R_f).

**Ledoit–Wolf (2008), Boot-TS.** Đã đối chiếu trực tiếp `reference/LedoitWolf2008_IEW_WP320.pdf`:
- v = (μ_a, μ_b, γ_a, γ_b) với γ là moment bậc hai không quy tâm.
- Δ̂ = f(v̂) với f(a,b,c,d) = a/√(c−a²) − b/√(d−b²).
- s(Δ̂) = √(∇f′Ψ̂∇f/T), trong đó Ψ̂ là HAC kernel QS tiền làm trắng VAR(1) (Andrews–Monahan).
- Bootstrap khối tròn ghép cặp: lấy lại cả khối của cặp (r_a, r_b) nên giữ tương quan giữa hai chuỗi. Ψ̂* = (1/l)Σζ_jζ_j′ từ tổng khối, đúng mục 3.2.2.
- d = |Δ̂|/s(Δ̂), d̃* = |Δ̂* − Δ̂|/s(Δ̂*), p = (#{d̃* ≥ d} + 1)/(M + 1) theo (9). CI theo (7).
- Cỡ khối chọn theo Algorithm 3.1 từ b ∈ {1,2,4,6,8,10}, với VAR(1) có chặn, stationary bootstrap phần dư (khối TB 5), K = 1000 (mức tối thiểu bài báo khuyến nghị), M_calib = 499, M = 4999, seed 20261211.
- Khác bài báo: lợi suất thô đơn, không phải lợi suất log vượt R_f.
- Giả thiết: chuỗi dừng, phụ thuộc yếu. Kiểm định có tính tiệm cận và bảo thủ hơn HAC.

**Jobson–Korkie/Memmel: BLOCKED.** Workspace không có PDF Jobson–Korkie (1981) và Memmel (2003), nên chưa đối chiếu được công thức với nguồn gốc. Không tính p-value; cột ghi BLOCKED.

| Bộ | Tiêu chuẩn | So sánh | m/σ đề xuất | m/σ đối chứng | Δ | p LW | b | CI 95% LW (năm hóa) |
|---|---|---|---:|---:|---:|---:|---:|---|
| FF48 | successive | vs Brodie | 1.024 | 1.024 | −0.0001 | 0.937 | 10 | [−0.0016; 0.0015] |
| FF48 | successive | vs Naive | 1.024 | 0.916 | +0.108 | 0.364 | 4 | [−0.128; 0.345] |
| FF48 | vip | vs Brodie | 1.024 | 1.024 | −0.0001 | 0.853 | 8 | [−0.0009; 0.0007] |
| FF48 | vip | vs Naive | 1.024 | 0.916 | +0.108 | 0.364 | 4 | [−0.129; 0.346] |
| FF100 | successive | vs Brodie | 1.068 | 1.067 | +0.0015 | 0.486 | 8 | [−0.0029; 0.0060] |
| FF100 | successive | vs Naive | 1.068 | 0.985 | +0.083 | 0.304 | 10 | [−0.076; 0.242] |
| FF100 | vip | vs Brodie | 1.068 | 1.067 | +0.0006 | 0.619 | 8 | [−0.0020; 0.0033] |
| FF100 | vip | vs Naive | 1.068 | 0.985 | +0.082 | 0.309 | 10 | [−0.077; 0.242] |

- Không cặp nào bác bỏ H0 ở mức 5% hay 1%. Mỗi kiểm định có 4999/4999 mẫu bootstrap hợp lệ. p là p thô của từng kiểm định riêng lẻ, không hiệu chỉnh đa kiểm định.
- **vs Brodie (chất lượng nghiệm).** Hai chuỗi có tương quan 0.99995–0.999998. Chênh lệch ≤1.6e−3 chủ yếu do dung sai dừng 1e−5 khi giải cùng bài toán (GĐ2 mục 7), không phải lợi thế tài chính của thuật toán. Ma trận VAR tiền làm trắng của cặp gần trùng có giá trị kỳ dị 112–248 trước khi chặn ở 0.97, nên p của các cặp này cần đọc cùng quy tắc chặn. Không kết luận hai phương pháp “tương đương thống kê” chỉ vì không bác bỏ H0; sự gần trùng được xác nhận bằng KKT và khoảng cách trọng số, không phải bằng kiểm định.
- **vs Naive (hiệu quả đầu tư).** m/σ của mô hình cao hơn 0.08–0.11, nhưng CI 95% LW chứa 0 và p = 0.30–0.36. Với 360 tháng, chưa đủ bằng chứng thống kê cho ưu thế m/σ.

## 5. Vòng quay danh mục và chi phí giao dịch (T07, T15; `turnover_by_year.csv`)

**Quy ước:**
- Danh mục mục tiêu x_t được mua đầu tháng 7 và giữ 12 tháng, trọng số trôi theo giá.
- Cuối tháng 6 năm t (t = 1..29), tỷ trọng thực tế x̃_t được tái cân bằng về x_{t+1}: TO_t = ½‖x_{t+1} − x̃_t‖₁, tính trên toàn bộ tài sản. Tài sản rời universe (D1) bị bán hết.
- Lần mua ban đầu ½‖x₁‖₁ = 50% tính phí ở 07/1976 nhưng không đưa vào trung bình VQ.
- Phí 50 bps × TO tại ngày giao dịch, gán cho năm bắt đầu sau giao dịch. Đơn vị: tỷ lệ giá trị danh mục, báo cáo theo %.

| Phương pháp | FF48 VQ TB / ĐLC (%) | FF48 VQ mục tiêu (3.1) | FF100 VQ TB / ĐLC (%) | FF100 VQ mục tiêu (3.1) |
|---|---|---:|---|---:|
| IRMFBFM nới lỏng (vip) | 32.32 / 14.21 | 32.67 | 55.13 / 18.80 | 54.85 |
| IRMFBFM nới lỏng (successive) | 32.27 / 14.18 | 32.62 | 54.89 / 18.77 | 54.62 |
| Brodie’s Alg. | 32.37 / 14.24 | 32.72 | 55.30 / 18.94 | 55.00 |
| Naive (1/N) | 5.93 / 2.06 | 0.00 | 4.49 / 1.79 | 0.28 |

- Naive có VQ giao dịch dương vì phải đưa tỷ trọng đã trôi giá về lại 1/N. Ở FF100, VQ mục tiêu của Naive khác 0 vì N thay đổi theo D1.
- VQ của mô hình cao gấp 5–12 lần Naive.

**Sau phí (S01/S02, toàn kỳ):**
- FF48: IRMFBFM nới lỏng có m 12.13% → 11.97% (m/σ 1.024 → 1.010); Naive 14.22% → 14.18% (0.916 → 0.913).
- FF100: IRMFBFM nới lỏng có m 15.59% → 15.31% (1.068 → 1.049); Naive 16.41% → 16.38% (0.985 → 0.983).
- Tính theo D9: m_net = m − phí·ΣTO/số năm, σ giữ nguyên.

## 6. Độ thỏa dụng (T08, T09, T16, T17)

**Quy ước:**
- U = m − (γ/2)σ² với γ = 2. m = 12·r̄ và σ = √12·s (ddof = 1) trên 60 tháng của từng giai đoạn (thập phân, báo cáo %). Dòng toàn kỳ là trung bình 6 giai đoạn.
- U net dùng m_net (mục 5).
- IRMFBFM nới lỏng dùng nghiệm theo tiêu chuẩn `vip`. Quy ước này tái tạo được Bảng 3.9 của Sơn từ Bảng 3.5 (GĐ1).

| Bộ | U gross / U net toàn kỳ (%) | IRMFBFM nới lỏng | Brodie’s Alg. | Naive |
|---|---|---|---|---|
| FF48 | | 10.73 / 10.56 | 10.73 / 10.56 | 11.78 / 11.75 |
| FF100 | | 13.44 / 13.17 | 13.44 / 13.17 | 13.62 / 13.59 |

**ΔU so với Naive** (T09/T17):
- FF48: −8.97% gross, −10.08% net (−1.06 / −1.18 điểm %).
- FF100: −1.26% gross, −3.06% net (−0.17 / −0.42 điểm %).
- Brodie gần như trùng IRMFBFM nới lỏng.

**Theo giai đoạn:**
- Mô hình có U cao hơn Naive ở FF48 07/1981–06/1991, và ở FF100 07/1981–06/2006 (5/6 giai đoạn).
- Naive cao hơn rất nhiều ở FF100 07/1976–06/1981 (19.57% so với 8.61%), kéo trung bình toàn kỳ xuống dưới Naive.

Với γ = 2, U ưu tiên lợi suất. Mô hình giảm σ nhưng lợi suất cũng thấp hơn, và phí tái cân bằng cao hơn làm khoảng cách rộng thêm.

## 7. Độ nhạy c và p (T18, T19, H05, H06)

**Thiết lập:**
- Tiêu chuẩn `vip`, ε = 1e−5, 30 cửa sổ × FF48/FF100. Lưới c ∈ {0, 0.1, 0.5, 1} với p = 1.1; p ∈ {1.1, 1.5, 2, 3} với c = 0.5.
- c = 0 và cấu hình cơ sở tái lập không đo thời gian: số vòng trùng GĐ2 ở 4/4 kiểm tra (c = 0 trùng IRFBSM ở cả 60 cửa sổ). CPU của hai cấu hình này lấy từ GĐ2, cùng giao thức.
- **Miền tham số:** cả 7 cấu hình thuộc nhóm A. Khi thay μ bằng cận trên μ + c/2^p (lớn nhất 0.967 tại c = 1, p = 1.1), điều kiện C(θ,μ) > α(1+α)/(1−α)² vẫn thỏa (0.264 > 0.136). Lưới không có cấu hình exploratory. Đây không phải chứng minh hội tụ cho biến thể.

| Bộ | Cấu hình | Vòng TB | Giảm TB so với IRFBSM | Min | T/H/T | Tối ưu/30 | γ_cuối·L TB |
|---|---|---:|---:|---:|---|---:|---:|
| FF48 | c=0 (IRFBSM) | 2048.3 | 0 | 0 | 0/30/0 | 30 | 0.583 |
| FF48 | c=0.1 | 2011.1 | 1.81% | 0.29% | 30/0/0 | 30 | 0.594 |
| FF48 | **c=0.5, p=1.1** | 1907.7 | 6.78% | 2.86% | 30/0/0 | 30 | 0.627 |
| FF48 | c=1 | 1811.0 | 11.45% | 6.07% | 30/0/0 | 30 | 0.662 |
| FF48 | p=1.5 | 1989.6 | 2.81% | −0.18% | 29/0/1 | 30 | 0.600 |
| FF48 | p=2 | 2024.0 | 1.16% | −0.66% | 21/1/8 | 30 | 0.590 |
| FF48 | p=3 | 2045.9 | 0.11% | −0.47% | 18/0/12 | 30 | 0.584 |
| FF100 | c=0 (IRFBSM) | 5573.6 | 0 | 0 | 0/30/0 | 30 | 0.608 |
| FF100 | c=0.1 | 5491.2 | 1.49% | 0.00% | 29/1/0 | 30 | 0.617 |
| FF100 | **c=0.5, p=1.1** | 5253.6 | 5.85% | −0.18% | 29/0/1 | 30 | 0.646 |
| FF100 | c=1 | 5005.1 | 10.31% | 1.81% | 30/0/0 | 30 | 0.680 |
| FF100 | p=1.5 | 5431.8 | 2.58% | −0.45% | 26/0/4 | 30 | 0.624 |
| FF100 | p=2 | 5519.6 | 0.98% | −0.72% | 17/0/13 | 30 | 0.614 |
| FF100 | p=3 | 5567.8 | 0.09% | −0.42% | 18/0/12 | 30 | 0.608 |

- **Theo c và p.** Số vòng giảm đơn điệu khi c tăng và tăng dần về mức IRFBSM khi p tăng. Cả 420 lượt đều đạt điều kiện dừng và kiểm tra tối ưu.
- **Lịch sử cỡ bước (cơ chế).**
  - γ_k chỉ giảm vài lần và ổn định chậm nhất ở vòng 7–10 trong mọi lượt.
  - μ_k giảm nhanh, nên nới lỏng chỉ tác động trong vài vòng đầu: γ_cuối lớn hơn (FF48: 0.627/L so với 0.583/L, tức +7.5%), sau đó thuật toán chạy với cỡ bước cố định.
  - Mức giảm số vòng xấp xỉ tỷ lệ với mức tăng γ_cuối.
  - p lớn làm μ_1 = c/2^p nhỏ, nên γ_cuối gần IRFBSM và lợi ích gần như mất.
- **m/σ và số tài sản** gần như không đổi theo c, p: m/σ 1.02413–1.02414 (FF48), 1.06753 (FF100). Lý do là mọi cấu hình đều giải cùng bài toán tới cùng dung sai.
- **CPU chỉ mang tính tham khảo** (4 tiến trình đồng thời). Ví dụ FF48 c = 0.1 có CPU TB 1.038 s, cao hơn c = 0 (0.971 s) dù ít vòng hơn; cấu hình này đo trong lượt độ nhạy, còn c = 0 lấy từ GĐ2.
- Cấu hình chính thức c = 0.5, p = 1.1 không chọn lại. Việc c = 1 cho kết quả tốt hơn chỉ là quan sát hậu nghiệm trên dữ liệu đánh giá.

## 8. Kết quả bất lợi và hạn chế

1. Không chênh lệch m/σ nào có ý nghĩa thống kê, kể cả so với Naive.
2. Độ thỏa dụng toàn kỳ của mô hình thấp hơn Naive trên cả hai bộ, trước và sau phí.
3. Turnover cao gấp 5–12 lần Naive; chi phí làm giảm m/σ 0.014–0.019.
4. Độ nhạy: p ≥ 1.5 tạo cửa sổ tăng số vòng (p = 2: 8/30 ở FF48, 13/30 ở FF100; p = 3: 12/30 mỗi bộ). Cấu hình cơ sở thua ở FF100 W6 (−0.18%).
5. LW với cặp gần trùng (vs Brodie) có VAR tiền làm trắng suy biến, phải chặn giá trị kỳ dị.
6. JK–Memmel BLOCKED.
7. Turnover chính khác định nghĩa trong `experiment.json` D9. Đã theo chỉ dẫn GĐ3, ghi ở `gd3.json`, và giữ VQ (3.1) để đối chiếu.
8. U toàn kỳ là trung bình 6 giai đoạn (theo Bảng 3.9 của Sơn), không phải U tính trực tiếp trên 360 tháng.

## 9. Nghiệm thu và đề xuất

**Đạt:** kiểm định LW đúng phương pháp bài báo; turnover giao dịch có trôi giá; utility theo D9; độ nhạy đủ 30 cửa sổ × 2 bộ; đủ bảng T06–T09, T14–T19 (cùng S01–S02) và hình H05–H06; 215 test đạt.

**Còn thiếu:** p JK–Memmel (cần hai PDF).

**Đề xuất (chưa thực hiện):** khi có PDF, đối chiếu công thức JK–Memmel rồi bổ sung cột p vào T06/T14 (chỉ tính từ chuỗi đã lưu). Sau đó sang GĐ4 viết Chương 3.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 3. Tôi chưa triển khai Giai đoạn 4.
