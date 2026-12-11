# Giai đoạn 10-B2 — Brodie w_pos và kiểm định m/σ

**Trạng thái REVIEW · 2026-12-12**

## 1. Phạm vi và bàn giao

Đã tiếp tục phương án B2 người dùng duyệt. Phạm vi gồm FF48 và FF100, 30 cửa sổ mỗi bộ, 60 tháng huấn luyện và 12 tháng kiểm tra mỗi cửa sổ. Chuỗi ngoài mẫu có 360 tháng từ 1976-07 đến 2006-06. Our Alg. dùng lại trọng số IRFBSM cải tiến, Case 3, tol 10⁻⁵ của GĐ6–7. Naive giữ 1/N. Quy tắc điền 0 FF100 và cách tái cân bằng hàng tháng theo mục tiêu của mỗi cửa sổ được giữ nguyên.

- Runner và cấu hình mới ở [stage10_b2.py](../../experiments/stage10_b2.py) và [stage_10_b2.json](../../configs/stage_10_b2.json). Manifest băm dữ liệu, mã nguồn, cấu hình và từng checkpoint lịch sử được đọc. Runner ghi checkpoint từng cửa sổ và từng cặp kiểm định, hỗ trợ tiếp tục cùng run-id sau khi đối chiếu manifest.
- Hoàn thiện hai bản nháp [brodie_lars.py](../../experiments/brodie_lars.py) và [ledoit_wolf_2008.py](../../experiments/ledoit_wolf_2008.py). Thêm [kiểm thử hồi quy](../../tests/test_stage10_b2.py) cho điểm gãy có bước 0, gradient, phương sai theo khối và cặp lợi suất suy biến.
- Output chính thức ở [stage10_b2_final_20261211](../../results/stage10_b2_final_20261211/). Hai lượt chẩn đoán trước khi chốt xử lý hòa được dừng ở phần bootstrap và còn checkpoint. Chỉ dùng lượt có hậu tố `final` để trích số liệu. Mã solver lịch sử, dữ liệu gốc, kết quả GĐ6–9 và Chương 3 giữ nguyên.

## 2. Công thức và cách kiểm chứng

Brodie chạy LARS có hai đẳng thức theo giai đoạn ε của hệ (11)–(16), xuất phát từ 0 và lấy giới hạn bậc 0 tại điểm gãy khả thi đầu tiên. Đầu vào là R/√T và ρ·1/√T, với ρ là lợi suất bình quân của danh mục 1/N chỉ tính trên train. Trên tập tổng trọng số bằng 1, ℓ₁ bằng 1 cộng hai lần tổng độ lớn vị thế âm. Khi mức phạt đủ lớn, nghiệm w_pos giải cùng bài toán phương sai với ràng buộc không bán khống như Our Alg. Khi các ứng viên vào tập active hòa ở cả hai bậc, xét chỉ số nhỏ nhất trước. Xử lý cả sự kiện thêm hoặc loại tài sản ngay tại điểm gãy. Phương án dùng nghiệm CLARABEL/SLSQP đã lưu để đối chiếu sau khi chạy. Các ngưỡng là 10⁻¹² cho vi phạm dấu, 10⁻¹⁰ cho từng đẳng thức và 10⁻⁸ cho sai số KKT tuyệt đối. [Brodie và cộng sự, bản arXiv v3](../../reference/Brodie2009_arXiv0708.0046v3.pdf)

| Bộ dữ liệu | Đạt KKT | Số điểm gãy | KKT lớn nhất | Chênh mục tiêu tuyệt đối lớn nhất | L1 tới nghiệm tham chiếu lớn nhất |
|---|---:|---:|---:|---:|---:|
| FF48 | 30/30 | 5–27 | 1,87×10⁻¹⁰ | 1,37×10⁻¹⁴ | 1,39×10⁻⁷ |
| FF100 | 30/30 | 9–32 | 1,87×10⁻⁹ | 9,41×10⁻¹⁴ | 2,52×10⁻⁵ |

Mức vi phạm đẳng thức lớn nhất trên hai bộ là 3,00×10⁻¹². Tất cả trọng số Brodie đều không âm. Cả 60 cửa sổ dùng đường LARS. Không có ca cần bộ giải dự phòng. Khoảng cách trọng số và sai khác lợi suất trong mẫu được lưu để đối chiếu bổ sung. [Chẩn đoán từng cửa sổ](../../results/stage10_b2_final_20261211/window_checks.csv)

## 3. Hiệu quả ngoài mẫu

| Bộ dữ liệu | Phương pháp | Lợi suất năm | Biến động năm | m/σ | Wealth ở 0 bps | Wealth ở 50 bps |
|---|---|---:|---:|---:|---:|---:|
| FF48 | Our Alg. | 12,125% | 11,867% | 1,021724 | 30,257 | 26,334 |
| FF48 | Brodie’s Alg. | 12,126% | 11,867% | 1,021809 | 30,270 | 26,341 |
| FF48 | Naive | 14,054% | 15,587% | 0,901678 | 45,836 | 43,331 |
| FF100 | Our Alg. | 15,483% | 14,633% | 1,058126 | 73,131 | 60,640 |
| FF100 | Brodie’s Alg. | 15,484% | 14,637% | 1,057872 | 73,135 | 60,600 |
| FF100 | Naive | 16,196% | 16,548% | 0,978748 | 82,326 | 79,012 |

Cột lợi suất, biến động và m/σ dùng lợi suất gộp. Lợi suất năm bằng 12 lần trung bình tháng, biến động năm bằng √12 lần độ lệch chuẩn mẫu tháng. Tính chi phí 0, 10, 25 và 50 bps trên turnover giao dịch L1 có trôi giá. Số active dùng ngưỡng |x| > 10⁻⁵. Kết quả gồm cả turnover mục tiêu, turnover giao dịch, Herfindahl, tỷ trọng và chuỗi wealth. [Tổng hợp](../../results/stage10_b2_final_20261211/summary.csv), [chi phí](../../results/stage10_b2_final_20261211/cost_summary.csv), [chuỗi tháng](../../results/stage10_b2_final_20261211/oos_monthly.csv)

## 4. Kiểm định hai phía

H₀ là hai m/σ bằng nhau. H₁ là hai m/σ khác nhau. JK–Memmel dùng công thức của GĐ8C với giả thiết i.i.d. chuẩn. LW Boot-TS dùng lợi suất thô theo quy ước của nghiên cứu. Cụ thể, với v gồm hai trung bình và hai moment bậc hai không quy tâm, lấy Δ̂ = f(v̂), trong đó f(v) là chênh lệch hai tỷ số tháng tính từ moment. Tính s² = ∇fᵀΨ̂∇f/T, dùng QS–HAC tiền làm trắng VAR(1), chặn giá trị kỳ dị ở 0,97 và hiệu chỉnh T/(T−4). Với từng mẫu tái lấy khối tròn ghép cặp, dùng tổng khối để tính s* và d* = |Δ̂*−Δ̂|/s*. Khi có M_valid mẫu hữu hiệu, p = (1 + số d* ≥ |Δ̂|/s)/(1 + M_valid). CI 95% đối xứng dùng phân vị 0,95 của d*. CI dưới đây đã nhân √12. Tỷ số mô tả dùng độ lệch chuẩn mẫu, nên chênh lệch m/σ mô tả và ước lượng LW từ moment chia T khác nhau theo hệ số √(T/(T−1)).

Hiệu chỉnh cỡ khối từ {1, 2, 4, 6, 8, 10} bằng VAR(1) và stationary bootstrap phần dư, khối trung bình 5, burn-in 100. Dùng K=1000, M_calib=499, M=4999, α=0,05 và seed 20261211. Nếu hai chuỗi trùng trong ngưỡng 10⁻¹² thì p để trống. Mẫu bootstrap có sai số chuẩn bằng 0 hoặc không hữu hạn bị loại. Nếu vượt 1% thì p để trống. Hiệu chỉnh Holm riêng theo mỗi phương pháp trên họ bốn giả thuyết. [Ledoit–Wolf, IEW Working Paper 320](../../reference/LedoitWolf2008_IEW_WP320.pdf)

| Bộ dữ liệu | Cặp (Our trừ đối chứng) | p JK–Memmel | p LW | Khối LW | CI 95% LW (năm hóa) |
|---|---|---:|---:|---:|---:|
| FF48 | Our − Brodie | 0,8181 | 0,8204 | 8 | [−0,000884; 0,000713] |
| FF48 | Our − Naive | 0,2773 | 0,3176 | 4 | [−0,117288; 0,357713] |
| FF100 | Our − Brodie | 0,8365 | 0,8488 | 8 | [−0,002539; 0,003048] |
| FF100 | Our − Naive | 0,3066 | 0,3534 | 6 | [−0,089131; 0,248107] |

Không bác bỏ H₀ ở mức 5% trong cả bốn cặp. p sau Holm đều bằng 1,000. Mỗi cặp có 4.999 mẫu bootstrap hợp lệ ở vòng kiểm định cuối. Tương quan Our–Brodie là 0,999998 trên FF48 và 0,999979 trên FF100. Cặp này phản ánh sai số số học và dung sai khi giải cùng bài toán. VAR tiền làm trắng của hai cặp gần trùng có giá trị kỳ dị trước chặn khoảng 174 và 281, do đó kết quả LW của hai cặp cần đọc cùng với quy tắc chặn và chẩn đoán KKT. [Kết quả kiểm định](../../results/stage10_b2_final_20261211/tests.csv), [chi tiết hiệu chỉnh](../../results/stage10_b2_final_20261211/tests/)

## 5. Tái lập và nghiệm thu

```bash
.venv/bin/python -B -m experiments.stage10_b2 --run-id stage10_b2_final_20261211 --resume
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m unittest discover -s tests -v
git diff --check
```

Lượt chính chạy mới với cùng lệnh runner và bỏ `--resume`, dùng bốn worker, mỗi worker một luồng BLAS/OpenMP. Muốn chạy lại từ đầu, chọn run-id mới. Lệnh resume đã đối chiếu hash và trả về run hoàn tất. Kiểm tra xác nhận đủ 360 tháng mỗi phương pháp và mức phí, tháng không trùng, phí 0 cho lợi suất gộp bằng lợi suất ròng và wealth khớp tích lũy lợi suất ròng. Bộ kiểm thử chạy **195 pass, 0 fail, 0 error, 0 skip**. Kiểm tra mô phỏng nhỏ dưới H₀ với 40 cặp i.i.d. đồng phân phối, K=3, M_calib=19 và M=99 cho 1/40 lần bác bỏ ở mức 5%. Đây là kiểm tra vận hành với ngân sách nhỏ. [Log unit test](stage_10_b2_tests.txt), [trạng thái hoàn tất](../../results/stage10_b2_final_20261211/complete.json)

Đã đạt tiêu chí nghiệm thu cho B2 trên hai bộ dữ liệu. Phần cần duyệt tiếp là đưa các bảng Our/Brodie/Naive và kiểm định vào Chương 3 theo phạm vi đã trình. Nên diễn giải Brodie như đối chiếu số cho cùng mô hình, và đọc kết quả so với Naive cùng với wealth và chi phí.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 10-B2. Tôi chưa triển khai giai đoạn tiếp theo.
